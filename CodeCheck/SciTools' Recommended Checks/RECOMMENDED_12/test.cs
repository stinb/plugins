class T {
  int F(object o) {
    try {
      return o.GetHashCode();
    } finally {
      System.Console.WriteLine("cleanup");   // UndCC_Valid
    }
  }

  int G(object o) {
    try {
      return o.GetHashCode();
    } finally {
      System.Console.WriteLine("cleanup");   // UndCC_Valid
    }
    System.Console.WriteLine("after");   // UndCC_Violation
  }

  int H(object o) {
    try {
      throw new System.Exception();
      System.Console.WriteLine("dead");   // UndCC_Violation
    } finally {
      System.Console.WriteLine("cleanup");   // UndCC_Valid
    }
  }

  int Nested(object o) {
    try {
      try {
        return o.GetHashCode();
      } finally {
        System.Console.WriteLine("inner");   // UndCC_Valid
      }
    } finally {   // UndCC_FalsePos
      System.Console.WriteLine("outer");
    }
  }
}
