#include "LevelConfigGlue.h"

namespace XXProject
{
    void LevelConfigGlue::Activate()
    {
        LevelConfigRequestBus::Handler::BusConnect();
    }

    void LevelConfigGlue::Deactivate()
    {
        LevelConfigRequestBus::Handler::BusDisconnect();
    }

    const LevelConstants& LevelConfigGlue::GetLevelConstants() const
    {
        return m_constants;
    }

    void LevelConfigGlue::SetLevelConstants(const LevelConstants& newConstants)
    {
        m_constants = newConstants;
    }
}
