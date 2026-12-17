library ieee;
use ieee.std_logic_1164.all;

entity Shared_Rules is
  generic (G_UNUSED : integer := 1;               -- UndCC_Violation
           G_USED : integer := 2);                -- UndCC_Valid
  port (a : in std_logic;
        b : out std_logic);
end Shared_Rules;

architecture rtl of Shared_Rules is
  signal s_setonly : std_logic;                   -- UndCC_Violation
  type rec is record
    fa : integer;                                 -- UndCC_Violation
    fb : integer;                                 -- UndCC_Valid
  end record;
  signal r : rec;                                 -- UndCC_Valid
  signal s_used : std_logic;                      -- UndCC_Valid
  type t_used is (u1);                            -- UndCC_Valid
  type t_unused is (v1, v2);                      -- UndCC_Violation
  signal sv : t_used;                             -- UndCC_Violation
  function called (x : integer) return integer is -- UndCC_Valid
  begin
    return x;
  end called;
  function never (x : integer) return integer is  -- UndCC_Violation
  begin
    return x;
  end never;
begin
  s_setonly <= a;
  s_used <= a;
  b <= s_used;
  sv <= u1;
  r.fa <= G_USED;
  b <= '1' when r.fb = 0 else '0';

  process (a)
    variable v_setonly : integer;                 -- UndCC_Violation
    variable v_ok : integer := called(1);         -- UndCC_Valid
  begin
    v_setonly := 1;
    v_ok := v_ok + 1;
  end process;
end rtl;
