package body Shared_Pkg is

   -- Known gap: Shared_File is genuinely closed, but from a different
   -- file (closer.adb); this file's own scan cannot see that, so the
   -- file object is (incorrectly) flagged as never closed.
   procedure Do_Open is
   begin
      Ada.Text_IO.Open (Shared_File, Ada.Text_IO.In_File, "shared.txt");  -- UndCC_FalsePos
   end Do_Open;

end Shared_Pkg;
