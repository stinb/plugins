procedure Test4 is
   Set_Only : Integer;  -- UndCC_Violation
   Used : Integer := 1; -- UndCC_Valid
   procedure Unused_Proc is -- UndCC_Violation
   begin
      null;
   end Unused_Proc;
begin
   Set_Only := Used;
end Test4;
