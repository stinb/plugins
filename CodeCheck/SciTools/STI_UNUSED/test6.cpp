class Holder {
public:
  int get() const { return shown; }
private:
  int shown = 1;
  int dead = 2;   // UndCC_Violation - only a class's own state, copy doesn't matter
};

int test6() {  // UndCC_Violation
  Holder h;
  Holder copy = h;
  return copy.get();
}
