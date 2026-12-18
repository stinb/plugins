class Test3 {
  private int unusedField;  // UndCC_Violation
  private int usedField;    // UndCC_Valid

  private void unusedMethod() {}  // UndCC_Violation

  private int usedMethod() { return usedField; }

  public int run() {
    int setOnly = 1;  // UndCC_Violation
    int read = usedMethod();
    return read;
  }
}

class Test3Native {
  private native void implementedElsewhere();  // UndCC_Valid
}
