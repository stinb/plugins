class Test0 {
  void func1(int x) {

  }

  void func2() {
    int okay1; okay1 = 1; func1(okay1);
    int okay2 = 1; ++okay2; func1(okay2);
    int okay3; okay3;
    int okay4; func1(okay4);
    for (int okay5 = 0; okay5 < 5; ++okay5) ;

    int violation1;     // UndCC_Violation
    int violation2 = 1; // UndCC_Violation
    int violation3; violation3 = 1; // UndCC_Violation - set, never read
    int violation4 = 1; ++violation4; // UndCC_Violation - set, never read
  }
}
