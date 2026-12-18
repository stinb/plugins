struct Whole { int a; int b; };   // UndCC_Valid - object is passed by value
struct Parts { int c; int d; };   // UndCC_Violation - only members are used

static void take(struct Whole w) { (void)w; }

void test5(void) {                // UndCC_Violation
  struct Whole whole;
  whole.a = 1;
  whole.b = 2;
  take(whole);

  struct Parts parts;             // UndCC_Violation
  parts.c = 1;
  parts.d = 2;
}
