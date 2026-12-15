with Ada.Text_IO;
with Ada.Sequential_IO;

procedure Test_7_6_1 is
   package Int_IO is new Ada.Sequential_IO (Integer);

   F : Ada.Text_IO.File_Type;
   G : Int_IO.File_Type;

   File_Name_Const : constant String := "data.txt";
   Form_Const      : constant String := "shared=yes";

begin
   Ada.Text_IO.Open (F, Ada.Text_IO.In_File, "literal_name.txt");  -- UndCC_Violation

   Ada.Text_IO.Open (F, Ada.Text_IO.In_File, Name => "literal_name2.txt");  -- UndCC_Violation

   Ada.Text_IO.Open (F, Ada.Text_IO.In_File, File_Name_Const);  -- UndCC_Valid

   Ada.Text_IO.Create (F, Name => File_Name_Const, Form => "shared=yes");  -- UndCC_Violation

   Ada.Text_IO.Create (F, Name => File_Name_Const, Form => Form_Const);  -- UndCC_Valid

   -- Positional Form argument (4th), an empty string literal, is still
   -- flagged; the non-string Mode argument is not mistaken for it.
   Ada.Text_IO.Open (F, Ada.Text_IO.In_File, File_Name_Const, "");  -- UndCC_Violation

   Int_IO.Open (G, Int_IO.In_File, "int_literal.dat");  -- UndCC_Violation

   Int_IO.Open (G, Int_IO.In_File, File_Name_Const);  -- UndCC_Valid

   -- A same-named user procedure unrelated to the I/O packages must not
   -- be flagged.
   declare
      procedure Open (X : String) is
      begin
         null;
      end Open;
   begin
      Open ("not an I/O call");  -- UndCC_Valid
   end;
end Test_7_6_1;
