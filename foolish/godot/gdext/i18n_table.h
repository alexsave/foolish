// i18n_table.h - the player's words, out of foolish/c/i18n and shared/c/i18n/languages.h.
#ifndef FOOLISH_I18N_TABLE_H
#define FOOLISH_I18N_TABLE_H

// The string of `key` in language `code`. English for a language that is not in the
// table; NULL for a key that is not.
const char *i18n_str(const char *code, const char *key);

// Language `i` in the menu's order, by field: its code, its own name, its flag, its short
// label, and "1" when it is written right to left ("" when not). NULL past the last one.
#define I18N_CODE    0
#define I18N_DISPLAY 1
#define I18N_FLAG    2
#define I18N_LABEL   3
#define I18N_RTL     4
const char *i18n_language(int i, int field);

#endif
