with Ada.Text_IO;
with Shared_Pkg;

procedure Closer is
begin
   Ada.Text_IO.Close (Shared_Pkg.Shared_File);
end Closer;
