#pragma once

#include <XXProject/LevelConfigBus.h>

namespace XXProject
{
    //! Simple singleton implementation of LevelConfigRequests.
    //! Stores a single LevelConstants instance accessed via static storage.
    //! Used until a proper system component is created in deferred phase.
    class LevelConfigGlue
        : public LevelConfigRequestBus::Handler
    {
    public:
        void Activate();
        void Deactivate();

        // LevelConfigRequestBus overrides
        const LevelConstants& GetLevelConstants() const override;
        void SetLevelConstants(const LevelConstants& newConstants) override;

    private:
        LevelConstants m_constants;
    };
}
