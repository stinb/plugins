int unique_four = 4;
static int scale(int x)                 // UndCC_Violation
{
  int y = x * 2;
  y += 3;
  y -= 1;
  if (y > 10)
    y = 10;
  return y;
}

int unique_five(void) { return 5; }

static int short_block(int a)           // UndCC_Valid
{
  return a + 7;
}

int unique_six(int z)
{
  int p = z + 21;
  int q = z + 22;
  int r = p * q + 13;                   // UndCC_Violation
  r -= p - 14;
  r += q * 15;
  r ^= 16;
  r |= 17;
  return r;
}
