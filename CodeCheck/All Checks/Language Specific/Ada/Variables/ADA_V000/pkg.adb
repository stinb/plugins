package body Pkg is
   BodySetOnly : Integer := 0; -- UndCC_Violation
   BodyRead : Integer := 0;    -- UndCC_Valid
   procedure Put (R : in out Rec) is
      LocConst : constant Integer := 5; -- UndCC_Violation
   begin
      PubSetOnly := 1;
      BodySetOnly := 2;
      R.A := Used + BodyRead;
   end Put;
   protected body Prot is
      procedure Put (V : Integer) is
      begin
         PV := V;
      end Put;
   end Prot;
end Pkg;
