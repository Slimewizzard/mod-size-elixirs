-- mod-size-elixirs : item definitions
-- 800000 = Noggenfogger Up (grow), 800001 = Noggenfogger Down (shrink)

DELETE FROM `item_template` WHERE `entry` IN (800000, 800001);

DROP TEMPORARY TABLE IF EXISTS `tmp_size_elixirs`;
CREATE TEMPORARY TABLE `tmp_size_elixirs` LIKE `item_template`;

-- Noggenfogger Up (grow)
INSERT INTO `tmp_size_elixirs` SELECT * FROM `item_template` WHERE `entry` = 31676;
UPDATE `tmp_size_elixirs` SET
    `entry` = 800000, `name` = 'Noggenfogger Up', `displayid` = 47904,
    `Quality` = 1, `ItemLevel` = 1, `RequiredLevel` = 0,
    `BuyCount` = 1, `BuyPrice` = 2000, `SellPrice` = 0,
    `stackable` = 20, `maxcount` = 0, `bonding` = 0,
    `spellid_1` = 800100, `spelltrigger_1` = 0, `spellcharges_1` = -1, `spellcooldown_1` = 0,
    `spellcategory_1` = 0, `spellcategorycooldown_1` = 0,
    `spellid_2` = 0, `spellid_3` = 0, `spellid_4` = 0, `spellid_5` = 0,
    `description` = 'Hopefully no drawbacks', `ScriptName` = '', `VerifiedBuild` = 0
    WHERE `entry` = 31676;
INSERT INTO `item_template` SELECT * FROM `tmp_size_elixirs`;
TRUNCATE `tmp_size_elixirs`;

-- Noggenfogger Down (shrink)
INSERT INTO `tmp_size_elixirs` SELECT * FROM `item_template` WHERE `entry` = 31676;
UPDATE `tmp_size_elixirs` SET
    `entry` = 800001, `name` = 'Noggenfogger Down', `displayid` = 37864,
    `Quality` = 1, `ItemLevel` = 1, `RequiredLevel` = 0,
    `BuyCount` = 1, `BuyPrice` = 2000, `SellPrice` = 0,
    `stackable` = 20, `maxcount` = 0, `bonding` = 0,
    `spellid_1` = 800101, `spelltrigger_1` = 0, `spellcharges_1` = -1, `spellcooldown_1` = 0,
    `spellcategory_1` = 0, `spellcategorycooldown_1` = 0,
    `spellid_2` = 0, `spellid_3` = 0, `spellid_4` = 0, `spellid_5` = 0,
    `description` = '', `ScriptName` = '', `VerifiedBuild` = 0
    WHERE `entry` = 31676;
INSERT INTO `item_template` SELECT * FROM `tmp_size_elixirs`;

DROP TEMPORARY TABLE `tmp_size_elixirs`;
