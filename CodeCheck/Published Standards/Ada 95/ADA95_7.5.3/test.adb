with System.Machine_Code; use System.Machine_Code;

package body Test_7_5_3 is

   -- A user-declared procedure that merely shares the name "Asm" with
   -- the Annex C construct, but lives in an unrelated package: must not
   -- be flagged.
   procedure Asm (S : String) is
   begin
      null;
   end Asm;

   procedure Do_Unrelated_Asm is
   begin
      Asm ("not a machine code insert");  -- UndCC_Valid
   end Do_Unrelated_Asm;

   -- Known gap: a subprogram rename hides the Annex C origin instead of
   -- being resolved back through it (see Developer's Note).
   procedure My_Asm (S : String; Volatile : Boolean) renames
     System.Machine_Code.Asm;

   procedure Do_Asm_Via_Rename is
   begin
      My_Asm ("nop", Volatile => True);  -- UndCC_FalseNeg
   end Do_Asm_Via_Rename;

   procedure Do_Asm is
   begin
      System.Machine_Code.Asm ("nop", Volatile => True);  -- UndCC_Violation
   end Do_Asm;

   -- Brought into direct visibility by "use System.Machine_Code":
   -- resolves to the same Asm procedure regardless of how it is spelled
   -- at the call site.
   procedure Do_Asm_Via_Use is
   begin
      Asm ("nop", Volatile => True);  -- UndCC_Violation
   end Do_Asm_Via_Use;

   procedure Do_Nothing is
   begin
      null;  -- UndCC_Valid
   end Do_Nothing;

end Test_7_5_3;
