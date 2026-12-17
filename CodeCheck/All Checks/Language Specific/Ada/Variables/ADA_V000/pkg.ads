package Pkg is
   type Rec is record
      A : Integer; -- UndCC_Valid - record components are not reported
   end record;
   PubSetOnly : Integer; -- UndCC_Violation
   Used : Integer;       -- UndCC_Valid
   procedure Put (R : in out Rec);
   protected Prot is
      procedure Put (V : Integer);
   private
      PV : Integer := 0; -- UndCC_Violation - set, never read
   end Prot;
end Pkg;
