int unique_one = 1;
static int scale(int x)                 // UndCC_Violation
{
  int y = x * 2;

  // line comment inside the block
  y += 3;
  /* block comment inside the block */
  y -= 1;

  if (y > 10)
    y = 10;
  return y;
}

int unique_two(void) { return 2; }

static int short_block(int a)           // UndCC_Valid - 4 lines, below the 5-line minimum
{
  return a + 7;
}

int unique_three(void)
{
  int p = 11;
  int q = 12;
  int r = p * q + 13;                   // UndCC_Violation - only part of the file
  r -= p - 14;
  r += q * 15;
  r ^= 16;
  r |= 17;
  int s = 99;
  return r + s;
}
