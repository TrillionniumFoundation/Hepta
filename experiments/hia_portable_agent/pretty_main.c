/* Fixed stdio adapter shared by all three compiled controls. */
#include <stdint.h>
#include <stdio.h>

extern size_t render(const unsigned char *, size_t, unsigned char *, size_t);
static unsigned char input[262145];
static unsigned char output[1048576];

int main(void) {
    size_t n = fread(input, 1, sizeof input, stdin);
    if (ferror(stdin)) return 3;
    size_t m = render(input, n, output, sizeof output);
    if (!m || m > sizeof output) return 2;
    if (fwrite(output, 1, m, stdout) != m || fflush(stdout)) return 3;
    return 0;
}
