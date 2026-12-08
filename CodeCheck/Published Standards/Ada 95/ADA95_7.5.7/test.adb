package body Test_7_5_7 is

   function Make_Access return Rec_Access is
   begin
      return Global_Rec'Unchecked_Access;  -- UndCC_Violation
   end Make_Access;

   -- Case-insensitive: Ada attribute names are not case-sensitive.
   function Make_Access_Caps return Rec_Access is
   begin
      return Global_Rec'UNCHECKED_ACCESS;  -- UndCC_Violation
   end Make_Access_Caps;

   -- Whitespace between the prefix and the tick must not hide it.
   function Make_Access_Spaced return Rec_Access is
   begin
      return Global_Rec 'Unchecked_Access;  -- UndCC_Violation
   end Make_Access_Spaced;

   function Make_Ordinary_Access return Rec_Access is
   begin
      return Global_Rec'Access;  -- UndCC_Valid
   end Make_Ordinary_Access;

end Test_7_5_7;
