with Ada.Text_IO;
with Ada.Sequential_IO;

procedure Test_7_6_2 is
   package Int_IO is new Ada.Sequential_IO (Integer);

   F1 : Ada.Text_IO.File_Type;
   F2 : Ada.Text_IO.File_Type;
   F3 : Int_IO.File_Type;
   F4 : Int_IO.File_Type;

begin
   Ada.Text_IO.Open (F1, Ada.Text_IO.In_File, "a.txt");  -- UndCC_Valid
   Ada.Text_IO.Close (F1);

   Ada.Text_IO.Open (F2, Ada.Text_IO.In_File, "b.txt");  -- UndCC_Violation

   Int_IO.Open (F3, Int_IO.In_File, "c.dat");  -- UndCC_Valid
   Int_IO.Close (F3);

   Int_IO.Create (F4, Int_IO.Out_File, "d.dat");  -- UndCC_Violation

   -- Named association, with File not listed first: still recognized.
   declare
      F5 : Ada.Text_IO.File_Type;
   begin
      Ada.Text_IO.Open (Mode => Ada.Text_IO.In_File, File => F5, Name => "e.txt");  -- UndCC_Valid
      Ada.Text_IO.Close (File => F5);
   end;

   -- Closed from a nested subprogram in the same file: still recognized,
   -- since every call in the file is scanned regardless of nesting.
   declare
      F6 : Ada.Text_IO.File_Type;

      procedure Close_It is
      begin
         Ada.Text_IO.Close (F6);
      end Close_It;
   begin
      Ada.Text_IO.Open (F6, Ada.Text_IO.In_File, "f.txt");  -- UndCC_Valid
      Close_It;
   end;
end Test_7_6_2;
