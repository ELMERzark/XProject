import azlmbr
import azlmbr.bus as bus
import azlmbr.editor as editor
import azlmbr.entity as entity
import azlmbr.math as math
import azlmbr.physics as physics

class TestM1AttackHit:
    def __init__(self):
        # 假设 TechnicalDirectorAgent 定义了以下 TypeIds
        self.player_entity_id = None
        self.enemy_entity_id = None
        self.player_stamina_component_id = azlmbr.entity.ComponentId(1)  # 占位，实际需要在场景中查找
        self.enemy_health_component_id = azlmbr.entity.ComponentId(2)  # 占位，实际需要在场景中查找

    def setup(self):
        """在场景中查找玩家和敌人实体。"""
        search_filter = entity.SearchFilter()
        search_filter.names = ["PlayerCube"]
        entities = entity.SearchBus(bus.Broadcast, "SearchEntities", search_filter)
        self.player_entity_id = entities[0] if entities else None

        search_filter.names = ["EnemyCube"]
        entities = entity.SearchBus(bus.Broadcast, "SearchEntities", search_filter)
        self.enemy_entity_id = entities[0] if entities else None

        if not self.player_entity_id or not self.enemy_entity_id:
            print("ERROR: Could not find PlayerCube or EnemyCube entities.")
            return False
        return True

    def run_test(self):
        """执行攻击测试。"""
        if not self.setup():
            return False

        # 1. 获取玩家初始体力值
        initial_stamina = editor.EditorComponentAPIBus(bus.Broadcast, "GetComponentProperty", self.player_entity_id, self.player_stamina_component_id, "Stamina")
        if not initial_stamina:
            print("ERROR: Could not get player stamina.")
            return False
        print(f"Initial Stamina: {initial_stamina[0].GetValue()}")

        # 2. 获取敌人初始生命值
        initial_health = editor.EditorComponentAPIBus(bus.Broadcast, "GetComponentProperty", self.enemy_entity_id, self.enemy_health_component_id, "HP")
        if not initial_health:
            print("ERROR: Could not get enemy HP.")
            return False
        print(f"Initial Enemy HP: {initial_health[0].GetValue()}")

        # 3. 模拟玩家按下攻击键（假设攻击是直接调用 PlayerStateComponent 的 SetState 方法，或触发输入事件）
        # 注意：这里用 azlmbr.bus.Event 来触发输入事件。假设 ProducerAgent 或 GameplayProgrammerAgent 定义了输入事件
        # 例如：azlmbr.bus.Event(self.player_entity_id, "AttackInput", azlmbr.math.Vector3(0.0, 0.0, 0.0))
        # 由于具体实现未知，暂时简化为直接触发一个状态切换
        # 在实际测试中，GameplayProgrammerAgent 需要确保这个 Event 能被正确触发。
        # 下面的代码是演示性的，需要根据实际实现调整。
        print("Simulating attack input...")
        # azlmbr.bus.Event(self.player_entity_id, "OnAttack", None)

        # 4. 等待游戏帧更新
        azlmbr.tick.TickRequestBus(bus.Broadcast, "WaitTick", 1)

        # 5. 获取玩家新的体力值和敌人的新生命值
        new_stamina = editor.EditorComponentAPIBus(bus.Broadcast, "GetComponentProperty", self.player_entity_id, self.player_stamina_component_id, "Stamina")
        new_health = editor.EditorComponentAPIBus(bus.Broadcast, "GetComponentProperty", self.enemy_entity_id, self.enemy_health_component_id, "HP")
        if not new_stamina or not new_health:
            print("ERROR: Could not get updated stats.")
            return False
        print(f"New Stamina: {new_stamina[0].GetValue()}")
        print(f"New Enemy HP: {new_health[0].GetValue()}")

        # 6. 验证结果
        expected_stamina = initial_stamina[0].GetValue() - 20  # 每次攻击消耗 20 体力
        expected_health = initial_health[0].GetValue() - 30  # 每次攻击造成 30 伤害

        if new_stamina[0].GetValue() == expected_stamina and new_health[0].GetValue() == expected_health:
            print("PASS: Attack correctly consumed stamina and reduced enemy HP.")
            return True
        else:
            print(f"FAIL: Stamina expected {expected_stamina}, got {new_stamina[0].GetValue()}. HP expected {expected_health}, got {new_health[0].GetValue()}.")
            return False

# 测试主入口
test = TestM1AttackHit()
result = test.run_test()
print(f"Test result: {'PASS' if result else 'FAIL'}")
