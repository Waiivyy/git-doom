// Headless doomgeneric driver.
//
// Replays a game from its config and a per-tic input log, then writes the
// final frame as PNG, the last N tics as an animated GIF and a JSON status.
// There is no window, no audio and no real clock: tics are run one by one
// from main(), so the same config and log always produce the same game.
//
// Input log: one character per tic.
//   w s    forward / back          a d    turn left / right
//   q e    strafe left / right     f      fire
//   u      use                     1-7    switch weapon
//   .      nothing

#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "doomgeneric.h"
#include "doomstat.h"
#include "d_items.h"
#include "d_loop.h"
#include "d_main.h"
#include "d_player.h"
#include "g_game.h"
#include "i_video.h"
#include "m_menu.h"

#include "gif.h"
#include "png.h"

#define MAX_WINDOW_TICS (35 * 120)
#define MAX_COMPLETIONS 64

extern int prndseed;
extern fixed_t forwardmove[2];
extern fixed_t sidemove[2];
void D_Display(void);

typedef struct
{
    unsigned char pix[SCREENWIDTH * SCREENHEIGHT];
    unsigned char pal[768];
} frame_t;

typedef struct
{
    int episode;
    int map;
    int tic;
} completion_t;

static struct
{
    const char *iwad;
    const char *log_path;
    const char *png_path;
    const char *gif_path;
    const char *status_path;
    int skill;
    int episode;
    int map;
    int seed;
    int turn;
    int window;
    long gif_max_bytes;
    int verbose;
    int exit_at;           // tests only: leave the level at this tic
} opt = {
    .skill = 3,
    .episode = 1,
    .map = 1,
    .turn = 390,           // 7 tics of turning is about 15 degrees
    .gif_max_bytes = 3000000,
};

static frame_t *capture_target;
static frame_t *frames;
static int frame_count;

static int player_dead;
static int death_tic = -1;
static int kills_before_level;
static completion_t completions[MAX_COMPLETIONS];
static int completion_count;

// doomgeneric platform hooks

void DG_Init(void)
{
}

void DG_DrawFrame(void)
{
    int i;

    if (capture_target == NULL)
        return;

    memcpy(capture_target->pix, I_VideoBuffer, SCREENWIDTH * SCREENHEIGHT);
    for (i = 0; i < 256; i++)
    {
        capture_target->pal[i * 3 + 0] = colors[i].r;
        capture_target->pal[i * 3 + 1] = colors[i].g;
        capture_target->pal[i * 3 + 2] = colors[i].b;
    }
}

void DG_SleepMs(uint32_t ms)
{
    (void) ms;
}

uint32_t DG_GetTicksMs(void)
{
    // A frozen clock keeps the engine's own tic scheduler idle.
    return 0;
}

int DG_GetKey(int *pressed, unsigned char *key)
{
    (void) pressed;
    (void) key;
    return 0;
}

void DG_SetWindowTitle(const char *title)
{
    (void) title;
}

static void usage(void)
{
    fprintf(stderr,
        "usage: doom-headless --iwad FILE [options]\n"
        "  --skill N          1-5 (default 3)\n"
        "  --episode N        1-4 (default 1)\n"
        "  --map N            1-9 (default 1)\n"
        "  --seed N           0-255, gameplay RNG offset (default 0)\n"
        "  --turn N           angle units per turning tic (default 390)\n"
        "  --log FILE         input log, one character per tic\n"
        "  --window N         tics at the end of the log to put in the GIF\n"
        "  --png FILE         final frame, 640x400\n"
        "  --gif FILE         animation of the window\n"
        "  --gif-max-bytes N  size budget for the GIF (default 3000000)\n"
        "  --status FILE      JSON status\n"
        "  --verbose          keep the engine's console output\n"
        "  --exit-at N        tests: exit the current level at tic N\n");
    exit(2);
}

static int parse_int(const char *s, int lo, int hi, const char *name)
{
    char *end;
    long v = strtol(s, &end, 10);

    if (*s == '\0' || *end != '\0' || v < lo || v > hi)
    {
        fprintf(stderr, "bad value for %s: %s\n", name, s);
        exit(2);
    }
    return (int) v;
}

static void parse_args(int argc, char **argv)
{
    int i;

    for (i = 1; i < argc; i++)
    {
        const char *a = argv[i];
        const char *v = i + 1 < argc ? argv[i + 1] : NULL;

        if (strcmp(a, "--verbose") == 0)
        {
            opt.verbose = 1;
            continue;
        }
        if (v == NULL)
            usage();
        i++;

        if (strcmp(a, "--iwad") == 0) opt.iwad = v;
        else if (strcmp(a, "--log") == 0) opt.log_path = v;
        else if (strcmp(a, "--png") == 0) opt.png_path = v;
        else if (strcmp(a, "--gif") == 0) opt.gif_path = v;
        else if (strcmp(a, "--status") == 0) opt.status_path = v;
        else if (strcmp(a, "--skill") == 0) opt.skill = parse_int(v, 1, 5, a);
        else if (strcmp(a, "--episode") == 0) opt.episode = parse_int(v, 1, 4, a);
        else if (strcmp(a, "--map") == 0) opt.map = parse_int(v, 1, 9, a);
        else if (strcmp(a, "--seed") == 0) opt.seed = parse_int(v, 0, 255, a);
        else if (strcmp(a, "--turn") == 0) opt.turn = parse_int(v, 1, 8192, a);
        else if (strcmp(a, "--window") == 0)
            opt.window = parse_int(v, 0, MAX_WINDOW_TICS, a);
        else if (strcmp(a, "--gif-max-bytes") == 0)
            opt.gif_max_bytes = parse_int(v, 10000, 100000000, a);
        else if (strcmp(a, "--exit-at") == 0)
            opt.exit_at = parse_int(v, 1, 10000000, a);
        else
            usage();
    }

    if (opt.iwad == NULL)
        usage();
}

static char *read_log(const char *path, int *len)
{
    FILE *f;
    char *buf = NULL;
    size_t cap = 0, n = 0;
    int c;

    *len = 0;
    if (path == NULL)
        return calloc(1, 1);

    f = fopen(path, "rb");
    if (f == NULL)
    {
        perror(path);
        exit(1);
    }

    while ((c = fgetc(f)) != EOF)
    {
        if (c == '\n' || c == '\r')
            continue;
        if (strchr("wsadqefu1234567.", c) == NULL)
        {
            fprintf(stderr, "bad input log character 0x%02x at tic %zu\n",
                    c, n + 1);
            exit(1);
        }
        if (n + 1 >= cap)
        {
            cap = cap ? cap * 2 : 4096;
            buf = realloc(buf, cap);
            if (buf == NULL)
            {
                fprintf(stderr, "out of memory\n");
                exit(1);
            }
        }
        buf[n++] = (char) c;
    }
    fclose(f);

    if (buf == NULL)
        buf = calloc(1, 1);
    else
        buf[n] = '\0';
    *len = (int) n;
    return buf;
}

static void build_cmd(char code, ticcmd_t *cmd)
{
    memset(cmd, 0, sizeof(*cmd));

    switch (code)
    {
      case 'w': cmd->forwardmove = forwardmove[1]; break;
      case 's': cmd->forwardmove = -forwardmove[1]; break;
      case 'q': cmd->sidemove = -sidemove[1]; break;
      case 'e': cmd->sidemove = sidemove[1]; break;
      case 'a': cmd->angleturn = opt.turn; break;
      case 'd': cmd->angleturn = -opt.turn; break;
      case 'f': cmd->buttons = BT_ATTACK; break;
      case 'u': cmd->buttons = BT_USE; break;
      case '1': case '2': case '3': case '4':
      case '5': case '6': case '7':
        cmd->buttons = BT_CHANGE | ((code - '1') << BT_WEAPONSHIFT);
        break;
      default:
        break;
    }
}

static void run_tic(const ticcmd_t *cmd)
{
    static ticcmd_t cmds[MAXPLAYERS];

    memset(cmds, 0, sizeof(cmds));
    cmds[consoleplayer] = *cmd;
    netcmds = cmds;

    M_Ticker();
    G_Ticker();
    gametic++;
}

static void after_tic(void)
{
    player_t *p = &players[consoleplayer];

    if (!player_dead && p->playerstate == PST_DEAD)
    {
        player_dead = 1;
        death_tic = gametic;
    }

    // Skip the tally screen and go straight to the next map. It would
    // otherwise wait for a key press and eat the player's moves.
    if (gamestate == GS_INTERMISSION && gameaction == ga_nothing)
    {
        if (completion_count < MAX_COMPLETIONS)
        {
            completions[completion_count].episode = gameepisode;
            completions[completion_count].map = gamemap;
            completions[completion_count].tic = gametic;
        }
        completion_count++;
        kills_before_level += p->killcount;
        G_WorldDone();
    }
}

static void render(frame_t *dst)
{
    capture_target = dst;
    // The melt effect waits on a real clock, so never start one.
    wipegamestate = gamestate;
    D_Display();
    capture_target = NULL;
}

static uint64_t frame_hash(const frame_t *f)
{
    uint64_t h = 1469598103934665603ULL;
    size_t i;

    for (i = 0; i < sizeof(f->pix); i++)
        h = (h ^ f->pix[i]) * 1099511628211ULL;
    for (i = 0; i < sizeof(f->pal); i++)
        h = (h ^ f->pal[i]) * 1099511628211ULL;
    return h;
}

static int write_gif(const char *path, int window_frames)
{
    static const struct { int scale, step; } plans[] = {
        {2, 2}, {1, 2}, {1, 3}, {1, 4}, {1, 6}, {1, 8}, {1, 12}, {1, 18},
    };
    gif_frame_t *sel;
    unsigned char *data = NULL;
    size_t size = 0;
    size_t p;
    FILE *f;
    int first = frame_count - window_frames;

    sel = malloc(sizeof(*sel) * (window_frames > 0 ? window_frames : 1));
    if (sel == NULL)
        return -1;

    for (p = 0; p < sizeof(plans) / sizeof(plans[0]); p++)
    {
        int step = plans[p].step;
        int n = 0;
        int i;

        // Count back from the final frame so it is always included.
        for (i = (window_frames - 1) % step; i < window_frames; i += step)
        {
            sel[n].pixels = frames[first + i].pix;
            sel[n].palette = frames[first + i].pal;
            sel[n].tics = step;
            n++;
        }

        free(data);
        size = gif_encode(sel, n, SCREENWIDTH, SCREENHEIGHT, plans[p].scale,
                          &data);
        if (size == 0)
        {
            free(sel);
            return -1;
        }
        if ((long) size <= opt.gif_max_bytes)
            break;
    }
    free(sel);

    f = fopen(path, "wb");
    if (f == NULL || fwrite(data, 1, size, f) != size)
    {
        if (f != NULL)
            fclose(f);
        free(data);
        return -1;
    }
    free(data);
    return fclose(f) == 0 ? 0 : -1;
}

static const char *weapon_name(weapontype_t w)
{
    static const char *names[] = {
        "fist", "pistol", "shotgun", "chaingun", "rocket launcher",
        "plasma rifle", "BFG 9000", "chainsaw", "super shotgun",
    };

    if (w >= 0 && w < (int) (sizeof(names) / sizeof(names[0])))
        return names[w];
    return "none";
}

static const char *state_name(void)
{
    switch (gamestate)
    {
      case GS_LEVEL: return "level";
      case GS_INTERMISSION: return "intermission";
      case GS_FINALE: return "finale";
      default: return "other";
    }
}

static int write_status(const char *path, uint64_t hash, int log_len)
{
    player_t *p = &players[consoleplayer];
    ammotype_t at = weaponinfo[p->readyweapon].ammo;
    FILE *f = fopen(path, "w");
    int i;

    if (f == NULL)
        return -1;

    fprintf(f, "{\n");
    fprintf(f, "  \"tics\": %d,\n", log_len);
    fprintf(f, "  \"gamestate\": \"%s\",\n", state_name());
    fprintf(f, "  \"episode\": %d,\n", gameepisode);
    fprintf(f, "  \"map\": %d,\n", gamemap);
    fprintf(f, "  \"map_name\": \"E%dM%d\",\n", gameepisode, gamemap);
    fprintf(f, "  \"health\": %d,\n", p->health > 0 ? p->health : 0);
    fprintf(f, "  \"armor\": %d,\n", p->armorpoints);
    fprintf(f, "  \"weapon\": \"%s\",\n", weapon_name(p->readyweapon));
    if (at == am_noammo)
        fprintf(f, "  \"ammo\": null,\n");
    else
        fprintf(f, "  \"ammo\": %d,\n", p->ammo[at]);
    fprintf(f, "  \"ammo_all\": {\"bullets\": %d, \"shells\": %d, "
               "\"cells\": %d, \"rockets\": %d},\n",
            p->ammo[am_clip], p->ammo[am_shell], p->ammo[am_cell],
            p->ammo[am_misl]);
    fprintf(f, "  \"kills\": %d,\n", kills_before_level + p->killcount);
    fprintf(f, "  \"level_kills\": %d,\n", p->killcount);
    fprintf(f, "  \"level_monsters\": %d,\n", totalkills);
    fprintf(f, "  \"level_items\": %d,\n", p->itemcount);
    fprintf(f, "  \"level_secrets\": %d,\n", p->secretcount);
    fprintf(f, "  \"dead\": %s,\n", player_dead ? "true" : "false");
    fprintf(f, "  \"death_tic\": %d,\n", death_tic);
    fprintf(f, "  \"episode_complete\": %s,\n",
            gamestate == GS_FINALE ? "true" : "false");
    fprintf(f, "  \"levels_completed\": %d,\n", completion_count);
    fprintf(f, "  \"completions\": [");
    for (i = 0; i < completion_count && i < MAX_COMPLETIONS; i++)
    {
        fprintf(f, "%s{\"map_name\": \"E%dM%d\", \"tic\": %d}",
                i ? ", " : "", completions[i].episode, completions[i].map,
                completions[i].tic);
    }
    fprintf(f, "],\n");
    fprintf(f, "  \"frame_hash\": \"%016llx\"\n", (unsigned long long) hash);
    fprintf(f, "}\n");

    return fclose(f) == 0 ? 0 : -1;
}

int main(int argc, char **argv)
{
    static char skill[4], episode[4], map[4];
    static char *dargv[32];
    int dargc = 0;
    int saved_stdout = -1;
    int log_len, total, window, i;
    char *log;
    uint64_t hash;

    parse_args(argc, argv);
    log = read_log(opt.log_path, &log_len);

    // Tic 0 is a fixed warm-up tic so even an empty log has a 3D view.
    total = log_len + 1;
    window = opt.window < total ? opt.window : total;
    if (window < 1)
        window = 1;

    frames = malloc(sizeof(frame_t) * window);
    if (frames == NULL)
    {
        fprintf(stderr, "out of memory\n");
        return 1;
    }

    snprintf(skill, sizeof(skill), "%d", opt.skill);
    snprintf(episode, sizeof(episode), "%d", opt.episode);
    snprintf(map, sizeof(map), "%d", opt.map);

    dargv[dargc++] = "doom";
    dargv[dargc++] = "-iwad";
    dargv[dargc++] = (char *) opt.iwad;
    dargv[dargc++] = "-skill";
    dargv[dargc++] = skill;
    dargv[dargc++] = "-warp";
    dargv[dargc++] = episode;
    dargv[dargc++] = map;
    dargv[dargc++] = "-mb";
    dargv[dargc++] = "32";
    dargv[dargc++] = "-config";
    dargv[dargc++] = "/dev/null";
    dargv[dargc++] = "-extraconfig";
    dargv[dargc++] = "/dev/null";
    dargv[dargc] = NULL;

    if (!opt.verbose)
    {
        int devnull = open("/dev/null", O_WRONLY);

        fflush(stdout);
        saved_stdout = dup(STDOUT_FILENO);
        if (devnull >= 0)
        {
            dup2(devnull, STDOUT_FILENO);
            close(devnull);
        }
    }

    prndseed = opt.seed;
    doomgeneric_Create(dargc, dargv);

    for (i = 0; i < total; i++)
    {
        ticcmd_t cmd;
        char code = i == 0 ? '.' : log[i - 1];

        // Dead players stay dead: only a restart brings them back.
        if (player_dead)
            code = '.';

        build_cmd(code, &cmd);
        run_tic(&cmd);
        after_tic();

        if (opt.exit_at == gametic && gamestate == GS_LEVEL)
            G_ExitLevel();

        if (i >= total - window)
            render(&frames[frame_count++]);
    }

    fflush(stdout);
    if (saved_stdout >= 0)
    {
        dup2(saved_stdout, STDOUT_FILENO);
        close(saved_stdout);
    }

    hash = frame_hash(&frames[frame_count - 1]);

    if (opt.png_path != NULL
     && png_write_indexed(opt.png_path, frames[frame_count - 1].pix,
                          SCREENWIDTH, SCREENHEIGHT, 2,
                          frames[frame_count - 1].pal) != 0)
    {
        fprintf(stderr, "failed to write %s\n", opt.png_path);
        return 1;
    }

    if (opt.gif_path != NULL && write_gif(opt.gif_path, frame_count) != 0)
    {
        fprintf(stderr, "failed to write %s\n", opt.gif_path);
        return 1;
    }

    if (opt.status_path != NULL && write_status(opt.status_path, hash, log_len) != 0)
    {
        fprintf(stderr, "failed to write %s\n", opt.status_path);
        return 1;
    }

    printf("%016llx\n", (unsigned long long) hash);
    return 0;
}
