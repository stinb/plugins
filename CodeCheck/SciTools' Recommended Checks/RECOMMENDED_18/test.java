public class Main {
  static void myMethod() {
      String s = ""; // UndCC_Violation
      String s1 = ""; // UndCC_Valid
      System.out.println(s1);
  }

  void setOnly() {
    int count = 0; // UndCC_Violation - set but never read
    count = 1;
  }
}
