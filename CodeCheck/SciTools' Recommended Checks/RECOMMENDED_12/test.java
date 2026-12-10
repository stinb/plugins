class T {
  int f(Object o) {
    try {
      return o.hashCode();
    } finally {
      System.out.println("cleanup");   // UndCC_Valid
    }
  }

  int g(Object o) {
    try {
      return o.hashCode();
    } finally {
      System.out.println("cleanup");   // UndCC_Valid
    }
    System.out.println("after");   // UndCC_Violation
  }

  int h(Object o) {
    try {
      throw new RuntimeException();
      System.out.println("dead");   // UndCC_FalseNeg
    } finally {
      System.out.println("cleanup");   // UndCC_Valid
    }
  }

  int nested(Object o) {
    try {
      try {
        return o.hashCode();
      } finally {
        System.out.println("inner");   // UndCC_Valid
      }
    } finally {   // UndCC_FalsePos
      System.out.println("outer");
    }
  }

  void noLocals() {
    return;
    System.out.println(1);   // UndCC_Violation
  }
}
