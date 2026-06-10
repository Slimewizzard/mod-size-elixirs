-- mod-size-elixirs : server-side custom spells (must mirror the client Spell.dbc patch)
--   800100 Noggenfogger Up   - CAST spell (DUMMY effect, self). Item casts this. "Use:" text.
--   800101 Noggenfogger Down - CAST spell (DUMMY effect, self).
--   800102 Enlarged          - AURA spell (APPLY_AURA + DUMMY, stack 5). The grow buff.
--   800103 Shrunken          - AURA spell (APPLY_AURA + DUMMY, stack 5). The shrink buff.

DELETE FROM `spell_dbc` WHERE `ID` IN (800100, 800101, 800102, 800103);

INSERT INTO `spell_dbc`
    (`ID`, `Attributes`, `CastingTimeIndex`, `RecoveryTime`, `DurationIndex`, `RangeIndex`,
     `EquippedItemClass`, `StartRecoveryCategory`, `StartRecoveryTime`,
     `CumulativeAura`, `Effect_1`, `EffectDieSides_1`, `EffectBasePoints_1`,
     `ImplicitTargetA_1`, `EffectAura_1`, `SchoolMask`, `SpellIconID`,
     `Name_Lang_enUS`, `Name_Lang_Mask`, `Description_Lang_enUS`, `Description_Lang_Mask`)
VALUES
    -- cast spells: DUMMY effect (3), no aura, normal GCD (133 / 1500ms)
    (800100, 0, 1, 0, 0, 1, -1, 133, 1500,
     0, 3, 1, 0,
     1, 0, 1, 2184,
     'Noggenfogger Up', 16712190, 'Become slightly larger. Stacks up to 5 times.', 16712190),

    (800101, 0, 1, 0, 0, 1, -1, 133, 1500,
     0, 3, 1, 0,
     1, 0, 1, 2390,
     'Noggenfogger Down', 16712190, 'Become slightly smaller. Stacks up to 5 times.', 16712190),

    -- aura spells: APPLY_AURA (6) + DUMMY aura (4), stackable to 5, no GCD (not cast)
    (800102, 0, 1, 0, 40, 1, -1, 0, 0,
     5, 6, 1, 0,
     1, 4, 1, 2184,
     'Enlarged', 16712190, 'You are larger than normal.', 16712190),

    (800103, 0, 1, 0, 40, 1, -1, 0, 0,
     5, 6, 1, 0,
     1, 4, 1, 2390,
     'Shrunken', 16712190, 'You are smaller than normal.', 16712190);

-- Bind the module's SpellScript (on cast spells) + AuraScript (on aura spells).
DELETE FROM `spell_script_names` WHERE `spell_id` IN (800100, 800101, 800102, 800103);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
    (800100, 'spell_size_elixir_cast'),
    (800101, 'spell_size_elixir_cast'),
    (800102, 'spell_size_elixir_aura'),
    (800103, 'spell_size_elixir_aura');
