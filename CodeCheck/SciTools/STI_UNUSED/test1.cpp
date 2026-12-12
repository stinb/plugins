#include "test1.h"

namespace
{
  struct Flag
  {
    operator bool() const { return true; }       // UndCC_Violation
    bool operator()(int x) { return x != 0; }    // UndCC_Violation
    operator int*() { return nullptr; }          // UndCC_Violation
  };
}

int main()
{
  headerFunction();
}
