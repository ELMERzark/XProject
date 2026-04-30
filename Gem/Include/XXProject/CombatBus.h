#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/Math/Vector3.h>

namespace XXProject
{
    //! CombatRequestBus: Interface for combat actions (attack, block, etc.)
    class CombatRequests
    {
    public:
        AZ_RTTI(CombatRequests, "{E1A2B3C4-D5E6-7890-ABCD-EF1234567890}");

        //! Perform an attack from the specified entity in the given direction.
        //! @param attackerId The entity performing the attack.
        //! @param direction  The direction of the attack (normalized).
        //! @param attackType Identifier for the type of attack (0 = light, 1 = heavy, etc.).
        virtual void Attack(AZ::EntityId attackerId, const AZ::Vector3& direction, int attackType) = 0;

        //! Begin blocking.
        //! @param blockerId The entity that starts blocking.
        virtual void StartBlock(AZ::EntityId blockerId) = 0;

        //! Stop blocking.
        //! @param blockerId The entity that stops blocking.
        virtual void StopBlock(AZ::EntityId blockerId) = 0;

        //! Apply damage to a target entity.
        //! @param targetId   The entity receiving damage.
        //! @param damageAmount The amount of damage to apply.
        //! @param damageType  Identifier for damage type (0 = physical, 1 = magical, etc.).
        virtual void ApplyDamage(AZ::EntityId targetId, float damageAmount, int damageType) = 0;

        //! Check if an entity is currently blocking.
        //! @param entityId The entity to check.
        //! @return True if the entity is blocking.
        virtual bool IsBlocking(AZ::EntityId entityId) const = 0;

    protected:
        ~CombatRequests() = default;
    };

    //! CombatRequestBus: EBus for combat requests.
    class CombatRequestBus
        : public AZ::EBus<CombatRequests>
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;
    };

    //! CombatNotificationBus: Interface for combat events (hit, damage taken, etc.)
    class CombatNotifications
    {
    public:
        AZ_RTTI(CombatNotifications, "{F2B3C4D5-E6F7-8901-ABCD-EF1234567891}");

        //! Notify that an attack was performed.
        //! @param attackerId The entity that attacked.
        //! @param targetId   The entity that was attacked (may be invalid if no target).
        //! @param attackType The type of attack.
        virtual void OnAttackPerformed(AZ::EntityId attackerId, AZ::EntityId targetId, int attackType) = 0;

        //! Notify that a block started.
        //! @param blockerId The entity that started blocking.
        virtual void OnBlockStarted(AZ::EntityId blockerId) = 0;

        //! Notify that a block ended.
        //! @param blockerId The entity that stopped blocking.
        virtual void OnBlockEnded(AZ::EntityId blockerId) = 0;

        //! Notify that an entity was hit (received damage).
        //! @param targetId     The entity that was hit.
        //! @param damageAmount The amount of damage taken.
        //! @param damageType   The type of damage.
        //! @param attackerId   The entity that caused the damage.
        virtual void OnHit(AZ::EntityId targetId, float damageAmount, int damageType, AZ::EntityId attackerId) = 0;

        //! Notify that an entity blocked an attack.
        //! @param blockerId The entity that blocked.
        //! @param attackerId The entity whose attack was blocked.
        virtual void OnBlockedAttack(AZ::EntityId blockerId, AZ::EntityId attackerId) = 0;

    protected:
        ~CombatNotifications() = default;
    };

    //! CombatNotificationBus: EBus for combat notifications.
    class CombatNotificationBus
        : public AZ::EBus<CombatNotifications>
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;
    };
} // namespace XXProject
