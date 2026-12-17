    with Ada.Text_IO; use Ada.Text_IO;
    procedure Hello is
		usedVar : String := "Hello World!"; -- UndCC_Valid
		unUsedVar: character := 'Z';        -- UndCC_Violation
		setOnly : Integer;                  -- UndCC_Violation
		okay : Integer := 1;                -- UndCC_Valid
		procedure Show (Used : Integer; Unused : Integer) is -- UndCC_Violation
		begin
			Put_Line (Integer'Image (Used));
		end Show;
    begin
       Put_Line (usedVar);
       setOnly := 2;
       Show (okay, 0);
    end Hello;
