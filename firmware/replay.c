/* Host reference for replaying MATLAB or timer edge CSV. */
#include "pwm_rx.h"
#include <stdio.h>
#include <inttypes.h>
#include <string.h>

static void emit(void *context, uint32_t index, int32_t symbol, uint32_t mismatch,
                 uint32_t candidate)
{
    fprintf((FILE *)context, "%" PRIu32 ",%" PRId32 ",%" PRIu32 ",%" PRIu32 "\n",
            index, symbol, mismatch, candidate);
}

static bool number(const char *str, uint32_t *v)
{
    if (!*str) return false;
    *v = 0;
    for (; *str; str++) {
        if (*str < '0' || *str > '9') return false;
        uint32_t digit = (uint32_t)(*str - '0');
        if (*v > (UINT32_MAX-digit)/10u) return false;
        *v = *v*10u + digit;
    }
    return true;
}

int main(int argc, char **argv)
{
    uint32_t sf, os, count, tick;
    if (argc != 5 || !number(argv[2],&sf) || !number(argv[3],&os) ||
        !number(argv[4],&count)) {
        fputs("Usage: replay edges.csv SF ticks_per_chip symbol_count\n", stderr);
        return 2;
    }
    FILE *in = fopen(argv[1],"r");
    if (!in) { perror("capture"); return 2; }
    pwm_rx s = {0};
    char line[80];
    unsigned rows = 0;
    if (!fgets(line,sizeof line,in) || strcspn(line,"\r\n")!=10 ||
        strncmp(line,"tick,level",10)) goto invalid;
    puts("index,symbol,mismatch_ticks,candidate");
    while (fgets(line,sizeof line,in)) {
        line[strcspn(line,"\r\n")] = 0;
        if (!*line) continue;
        char *comma = strchr(line,',');
        if (!comma || (comma[1]!='0' && comma[1]!='1') || comma[2]) goto invalid;
        *comma = 0;
        unsigned level = (unsigned)(comma[1]-'0');
        if (!number(line,&tick)) goto invalid;
        if (rows==0) {
            if (!pwm_init(&s,sf,os,count,tick,level,emit,stdout)) goto invalid;
        } else if (!pwm_update(&s,tick,level)) goto invalid;
        rows++;
    }
    if (ferror(in) || rows<2 || !s.finished) goto invalid;
    fclose(in);
    if (!s.locked) { fputs("no_sfd\n",stderr); return 3; }
    if (s.complete<count) { fputs("truncated\n",stderr); return 4; }
    return 0;
invalid:
    fclose(in);
    fputs("Invalid capture or configuration\n",stderr);
    return 2;
}
