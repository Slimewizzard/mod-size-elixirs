/*
 * mod-size-elixirs
 *
 * Grow/shrink elixirs that resize a player in discrete steps as a timed, stackable
 * buff. Server-side logic + a small client Spell.dbc patch (custom spells 800100
 * "Enlarged" / 800101 "Shrunken").
 *
 * How it works:
 *   - Each item casts its custom spell on use (drink animation, GCD, cooldown, and
 *     item consumption are all handled natively by the cast).
 *   - The spell carries a harmless DUMMY aura; we PreventHitDefaultEffect and instead
 *     manage one buff aura ourselves: 800100 stacked +step (enlarged) OR 800101
 *     stacked -step (shrunken). The aura IS the state -> it shows in the buff bar with
 *     stacks, persists across relog (core saves it), and is right-click cancellable.
 *   - We drive the actual size via SetObjectScale (exact asymmetric tuning).
 *   - When the aura is removed (right-click cancel, expiry, or stepping back to 0),
 *     the AuraScript resets the player to normal size.
 *
 * The two items share a single integer "step" derived from whichever aura is present,
 * so grow and shrink cleanly counter each other (you always pass through 0).
 */

#include "Chat.h"
#include "Config.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellAuras.h"
#include "SpellScript.h"

#include <algorithm>
#include <cstdlib>

enum SizeElixirSpells
{
    SPELL_GROW_CAST   = 800100, // item-use cast spells (DUMMY; drink anim + cooldown)
    SPELL_SHRINK_CAST = 800101,
    SPELL_ENLARGED    = 800102, // the buff auras (stackable)
    SPELL_SHRUNKEN    = 800103
};

namespace
{
    struct SizeConfig
    {
        bool   Enable          = true;
        int32  MaxSteps        = 5;
        float  GrowStepScale   = 0.03f;   // per grow step  (+5 => 1.15)
        float  ShrinkStepScale = 0.018f;  // per shrink step (-5 => 0.91)
        float  MinScale        = 0.30f;
        float  MaxScale        = 3.00f;
        uint32 Duration        = 3600;    // seconds the buff lasts (from last use)
        bool   AllowInCombat   = false;
        bool   Announce        = true;
    };

    SizeConfig sCfg;

    float ScaleForStep(int32 step)
    {
        float per = (step >= 0) ? sCfg.GrowStepScale : sCfg.ShrinkStepScale;
        return std::clamp(1.0f + static_cast<float>(step) * per, sCfg.MinScale, sCfg.MaxScale);
    }

    // Current step from the player's auras: + = enlarged stacks, - = shrunken stacks.
    int32 CurrentStep(Player* player)
    {
        if (Aura* a = player->GetAura(SPELL_ENLARGED))
            return static_cast<int32>(a->GetStackAmount());
        if (Aura* a = player->GetAura(SPELL_SHRUNKEN))
            return -static_cast<int32>(a->GetStackAmount());
        return 0;
    }

    void ApplyScaleForStep(Player* player, int32 step)
    {
        player->SetObjectScale(step == 0 ? 1.0f : ScaleForStep(step));
    }
}

// Loads config on startup / reload.
class SizeElixirs_World : public WorldScript
{
public:
    SizeElixirs_World() : WorldScript("SizeElixirs_World") { }

    void OnAfterConfigLoad(bool /*reload*/) override
    {
        sCfg.Enable          = sConfigMgr->GetOption<bool>("SizeElixirs.Enable", true);
        sCfg.MaxSteps        = sConfigMgr->GetOption<int32>("SizeElixirs.MaxSteps", 5);
        sCfg.GrowStepScale   = sConfigMgr->GetOption<float>("SizeElixirs.GrowStepScale", 0.03f);
        sCfg.ShrinkStepScale = sConfigMgr->GetOption<float>("SizeElixirs.ShrinkStepScale", 0.018f);
        sCfg.MinScale        = sConfigMgr->GetOption<float>("SizeElixirs.MinScale", 0.30f);
        sCfg.MaxScale        = sConfigMgr->GetOption<float>("SizeElixirs.MaxScale", 3.00f);
        sCfg.Duration        = sConfigMgr->GetOption<uint32>("SizeElixirs.Duration", 3600);
        sCfg.AllowInCombat   = sConfigMgr->GetOption<bool>("SizeElixirs.AllowInCombat", false);
        sCfg.Announce        = sConfigMgr->GetOption<bool>("SizeElixirs.Announce", true);

        if (sCfg.MaxSteps < 1)
            sCfg.MaxSteps = 1;
        if (sCfg.MaxSteps > 255)
            sCfg.MaxSteps = 255; // aura stack amount is a uint8
    }
};

// Item-use cast spells (800100/800101): step logic + applying the buff aura.
class spell_size_elixir_cast : public SpellScriptLoader
{
public:
    spell_size_elixir_cast() : SpellScriptLoader("spell_size_elixir_cast") { }

    class spell_size_elixir_SpellScript : public SpellScript
    {
        PrepareSpellScript(spell_size_elixir_SpellScript);

        int32 Delta() const { return m_scriptSpellId == SPELL_GROW_CAST ? +1 : -1; }

        SpellCastResult CheckCast()
        {
            Player* caster = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
            if (!caster || !sCfg.Enable)
                return SPELL_FAILED_DONT_REPORT;

            if (!sCfg.AllowInCombat && caster->IsInCombat())
            {
                ChatHandler(caster->GetSession()).PSendSysMessage("You cannot use this while in combat.");
                return SPELL_FAILED_DONT_REPORT;
            }

            int32 cur  = CurrentStep(caster);
            int32 next = std::clamp(cur + Delta(), -sCfg.MaxSteps, sCfg.MaxSteps);
            if (next == cur)
            {
                ChatHandler(caster->GetSession()).PSendSysMessage(Delta() > 0
                    ? "You are already as large as the elixir can make you."
                    : "You are already as small as the elixir can make you.");
                return SPELL_FAILED_DONT_REPORT; // at the cap; abort so the item isn't consumed
            }
            return SPELL_CAST_OK;
        }

        void HandleApply(SpellEffIndex /*effIndex*/)
        {
            // Cast spell carries only a DUMMY effect (no aura of its own); we apply and
            // manage the separate buff aura spells here.
            Player* caster = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
            if (!caster)
                return;

            int32 cur  = CurrentStep(caster);
            int32 next = std::clamp(cur + Delta(), -sCfg.MaxSteps, sCfg.MaxSteps);

            if (next == 0)
            {
                // Back to normal: removing the aura triggers the reset in the AuraScript.
                caster->RemoveAura(SPELL_ENLARGED);
                caster->RemoveAura(SPELL_SHRUNKEN);
            }
            else
            {
                uint32 wantAura  = next > 0 ? SPELL_ENLARGED : SPELL_SHRUNKEN;
                uint32 otherAura = next > 0 ? SPELL_SHRUNKEN : SPELL_ENLARGED;
                uint8  stacks    = static_cast<uint8>(std::abs(next));

                if (caster->HasAura(otherAura))
                    caster->RemoveAura(otherAura);

                if (Aura* aura = caster->GetAura(wantAura))
                {
                    aura->SetStackAmount(stacks);
                    aura->RefreshDuration();
                }
                else if (Aura* aura = caster->AddAura(wantAura, caster))
                {
                    aura->SetStackAmount(stacks);
                    aura->SetMaxDuration(static_cast<int32>(sCfg.Duration) * IN_MILLISECONDS);
                    aura->SetDuration(static_cast<int32>(sCfg.Duration) * IN_MILLISECONDS);
                }

                ApplyScaleForStep(caster, next);
            }

            if (sCfg.Announce)
            {
                ChatHandler ch(caster->GetSession());
                if (next == 0)
                    ch.PSendSysMessage("You return to your normal size.");
                else
                    ch.PSendSysMessage("You feel yourself {}.", Delta() > 0 ? "growing" : "shrinking");
            }
        }

        void Register() override
        {
            OnCheckCast += SpellCheckCastFn(spell_size_elixir_SpellScript::CheckCast);
            OnEffectHitTarget += SpellEffectFn(spell_size_elixir_SpellScript::HandleApply, EFFECT_0, SPELL_EFFECT_DUMMY);
        }
    };

    SpellScript* GetSpellScript() const override { return new spell_size_elixir_SpellScript(); }
};

// Buff auras (800102/800103): reset size when the buff is removed (cancel / expiry / step to 0).
class spell_size_elixir_aura : public SpellScriptLoader
{
public:
    spell_size_elixir_aura() : SpellScriptLoader("spell_size_elixir_aura") { }

    class spell_size_elixir_AuraScript : public AuraScript
    {
        PrepareAuraScript(spell_size_elixir_AuraScript);

        void OnRemove(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
        {
            Player* player = GetTarget() ? GetTarget()->ToPlayer() : nullptr;
            if (!player)
                return;

            // If the other size aura is still present (defensive), leave its scale alone.
            if (player->HasAura(SPELL_ENLARGED) || player->HasAura(SPELL_SHRUNKEN))
                return;

            player->SetObjectScale(1.0f);
        }

        void Register() override
        {
            OnEffectRemove += AuraEffectRemoveFn(spell_size_elixir_AuraScript::OnRemove, EFFECT_0, SPELL_AURA_DUMMY, AURA_EFFECT_HANDLE_REAL);
        }
    };

    AuraScript* GetAuraScript() const override { return new spell_size_elixir_AuraScript(); }
};

// Re-applies the visual scale on login (the core restores the aura, but object scale is not saved).
class SizeElixirs_Player : public PlayerScript
{
public:
    SizeElixirs_Player() : PlayerScript("SizeElixirs_Player") { }

    void OnPlayerLogin(Player* player) override
    {
        if (!sCfg.Enable)
            return;

        int32 step = CurrentStep(player);
        if (step != 0)
            ApplyScaleForStep(player, step);
    }
};

void Addmod_size_elixirsScripts()
{
    new SizeElixirs_World();
    new spell_size_elixir_cast();
    new spell_size_elixir_aura();
    new SizeElixirs_Player();
}
