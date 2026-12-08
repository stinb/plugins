package Test_7_5_7 is

   type Rec is limited record
      A : Integer;
   end record;

   type Rec_Access is access all Rec;

   Global_Rec : aliased Rec;

   function Make_Access return Rec_Access;
   function Make_Access_Caps return Rec_Access;
   function Make_Access_Spaced return Rec_Access;
   function Make_Ordinary_Access return Rec_Access;

end Test_7_5_7;
