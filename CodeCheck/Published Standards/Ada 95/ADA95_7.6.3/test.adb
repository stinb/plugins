with Ada.Sequential_IO;
with Ada.Direct_IO;
with Ada.Streams.Stream_IO;

procedure Test_7_6_3 is
   type Rec is record
      A : Integer;
   end record;

   type Rec_Access is access Rec;
   subtype Rec_Access_Sub is Rec_Access;

   package Ptr_Seq_IO is new Ada.Sequential_IO (Rec_Access);  -- UndCC_Violation
   package Ptr_Sub_IO is new Ada.Sequential_IO (Rec_Access_Sub);  -- UndCC_Violation
   package Ptr_Dir_IO is new Ada.Direct_IO (Rec_Access);  -- UndCC_Violation
   package Int_Seq_IO is new Ada.Sequential_IO (Integer);  -- UndCC_Valid
   package Rec_Seq_IO is new Ada.Sequential_IO (Rec);  -- UndCC_Valid

   S : Ada.Streams.Stream_IO.Stream_Access;
   P : Rec_Access;
   N : Integer;
   R : Rec;

begin
   Rec_Access'Write (S, P);  -- UndCC_Violation
   Rec_Access'Read (S, P);  -- UndCC_Violation
   Rec_Access'Output (S, P);  -- UndCC_Violation
   P := Rec_Access'Input (S);  -- UndCC_Violation
   Rec_Access_Sub'Write (S, P);  -- UndCC_Violation

   Integer'Write (S, N);  -- UndCC_Valid
   Rec'Write (S, R);  -- UndCC_Valid

   null;
end Test_7_6_3;
