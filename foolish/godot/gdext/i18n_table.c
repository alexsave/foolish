// i18n_table.c - see i18n_table.h.
#include "i18n_table.h"
#include "../../c/i18n/keys.h"
#include "../../../shared/c/i18n/languages.h"

#include <string.h>

extern const char *const FS_STRINGS_EN[FS_K_COUNT];
extern const char *const FS_STRINGS_RU[FS_K_COUNT];
extern const char *const FS_STRINGS_KO[FS_K_COUNT];
extern const char *const FS_STRINGS_ZH[FS_K_COUNT];
extern const char *const FS_STRINGS_VI[FS_K_COUNT];
extern const char *const FS_STRINGS_ES[FS_K_COUNT];
extern const char *const FS_STRINGS_PT[FS_K_COUNT];
extern const char *const FS_STRINGS_FR[FS_K_COUNT];
extern const char *const FS_STRINGS_DE[FS_K_COUNT];
extern const char *const FS_STRINGS_IT[FS_K_COUNT];
extern const char *const FS_STRINGS_JA[FS_K_COUNT];
extern const char *const FS_STRINGS_PL[FS_K_COUNT];
extern const char *const FS_STRINGS_UK[FS_K_COUNT];
extern const char *const FS_STRINGS_TR[FS_K_COUNT];
extern const char *const FS_STRINGS_ID[FS_K_COUNT];
extern const char *const FS_STRINGS_TH[FS_K_COUNT];
extern const char *const FS_STRINGS_NL[FS_K_COUNT];
extern const char *const FS_STRINGS_SV[FS_K_COUNT];
extern const char *const FS_STRINGS_DA[FS_K_COUNT];
extern const char *const FS_STRINGS_NO[FS_K_COUNT];
extern const char *const FS_STRINGS_FI[FS_K_COUNT];
extern const char *const FS_STRINGS_CS[FS_K_COUNT];
extern const char *const FS_STRINGS_RO[FS_K_COUNT];
extern const char *const FS_STRINGS_HE[FS_K_COUNT];
extern const char *const FS_STRINGS_AR[FS_K_COUNT];

static const char *const *const TABLE[] = {
    [FS_L_EN] = FS_STRINGS_EN,
    [FS_L_RU] = FS_STRINGS_RU,
    [FS_L_KO] = FS_STRINGS_KO,
    [FS_L_ZH] = FS_STRINGS_ZH,
    [FS_L_VI] = FS_STRINGS_VI,
    [FS_L_ES] = FS_STRINGS_ES,
    [FS_L_PT] = FS_STRINGS_PT,
    [FS_L_FR] = FS_STRINGS_FR,
    [FS_L_DE] = FS_STRINGS_DE,
    [FS_L_IT] = FS_STRINGS_IT,
    [FS_L_JA] = FS_STRINGS_JA,
    [FS_L_PL] = FS_STRINGS_PL,
    [FS_L_UK] = FS_STRINGS_UK,
    [FS_L_TR] = FS_STRINGS_TR,
    [FS_L_ID] = FS_STRINGS_ID,
    [FS_L_TH] = FS_STRINGS_TH,
    [FS_L_NL] = FS_STRINGS_NL,
    [FS_L_SV] = FS_STRINGS_SV,
    [FS_L_DA] = FS_STRINGS_DA,
    [FS_L_NO] = FS_STRINGS_NO,
    [FS_L_FI] = FS_STRINGS_FI,
    [FS_L_CS] = FS_STRINGS_CS,
    [FS_L_RO] = FS_STRINGS_RO,
    [FS_L_HE] = FS_STRINGS_HE,
    [FS_L_AR] = FS_STRINGS_AR,
};
// A language with no string table does not compile.
_Static_assert(sizeof TABLE / sizeof TABLE[0] == FS_L_COUNT, "a string table for every language");

const char *i18n_str(const char *code, const char *key) {
    int lang = FS_L_EN;
    for (int i = 0; i < FS_L_COUNT; i++) if (!strcmp(FS_LANGUAGES[i].code, code)) lang = i;
    for (int k = 0; k < FS_K_COUNT; k++) if (!strcmp(FS_KEY_NAME[k], key)) return TABLE[lang][k];
    return NULL;
}

const char *i18n_language(int i, int field) {
    if (i < 0 || i >= FS_L_COUNT) return NULL;
    const FsLanguage *l = &FS_LANGUAGES[i];
    switch (field) {
        case I18N_CODE:    return l->code;
        case I18N_DISPLAY: return l->display;
        case I18N_FLAG:    return l->flag;
        case I18N_LABEL:   return l->label;
        case I18N_RTL:     return l->rtl ? "1" : "";
        default:           return NULL;
    }
}
