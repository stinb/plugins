unit T;
interface
type
  TFoo = class
    procedure M(a: integer);
    function F(a: integer): integer;
    constructor Create(a: integer);
    destructor Destroy; override;
  end;
procedure Dead(a: integer);
function Alive(a: integer): integer;
procedure RaiseInTry(a: integer);
procedure Nested(a: integer);
implementation
constructor TFoo.Create(a: integer);
begin
  exit;
  a := 1; (* UndCC_Violation *)
end;
destructor TFoo.Destroy;
begin
  exit;
  Writeln(1); (* UndCC_Violation *)
end;
procedure TFoo.M(a: integer);
begin
  exit;
  a := 1; (* UndCC_Violation *)
end;
function TFoo.F(a: integer): integer;
begin
  F := a; (* UndCC_Valid *)
  exit;
  a := 2; (* UndCC_Violation *)
end;
procedure Dead(a: integer);
begin
  exit;
  a := 1; (* UndCC_Violation *)
end;
function Alive(a: integer): integer;
begin
  Alive := a; (* UndCC_Valid *)
  exit;
end;
procedure RaiseInTry(a: integer);
begin
  try
    raise Exception.Create('x');
  finally (* UndCC_FalsePos *)
    a := 0;
  end;
end;
procedure Nested(a: integer);
begin
  try
    try
      exit;
    finally
      a := 1; (* UndCC_Valid *)
    end;
  finally (* UndCC_FalsePos *)
    a := 2;
  end;
end;
end.
