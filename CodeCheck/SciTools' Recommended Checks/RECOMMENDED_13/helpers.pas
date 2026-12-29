unit helpers;
interface
type
  IThing = interface
    procedure Ping;
  end;
  TThing = class(TInterfacedObject, IThing)
    procedure Ping;
    procedure Dead;
  end;
implementation
procedure TThing.Ping;
begin
end;
procedure TThing.Dead; (* UndCC_Violation(0) *)
begin
end;
end.
