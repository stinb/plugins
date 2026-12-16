class Test {
  private String x; // UNDCC_Violation
  private double y; // UNDCC_Valid
  private char z; // UNDCC_Violation
  
  double test() {
    return y;
  }
}

class Test2 implements java.io.Serializable {
  private static final long serialVersionUID = 1L; // UNDCC_Valid
  private int set; // UNDCC_Violation - set, never read
  private int read; // UNDCC_Valid
  public int open; // UNDCC_Violation(0) - public, never read
  private int x; // UNDCC_Violation - only incremented

  void test() {
    set = 1;
    int local = read;
    x++;
  }
}
