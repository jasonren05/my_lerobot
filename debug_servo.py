import sys
import os
import time

# ==========================================
# 1. 环境修复 (保持不变)
# ==========================================
current_dir = os.getcwd()
src_path = os.path.join(current_dir, "src")
if src_path not in sys.path:
    sys.path.insert(0, src_path)

# ==========================================
# 2. 导入与伪造
# ==========================================
print(">>> 正在加载驱动库...")
try:
    # 只导入总线类，这个上次成功了
    from lerobot.motors.feetech import FeetechMotorsBus
    print(" ✅ 成功导入 FeetechMotorsBus")
except ImportError:
    print(" ❌ 无法导入 FeetechMotorsBus，请检查路径")
    sys.exit(1)

# !!! 核心魔法：伪造一个电机类 !!!
# 既然找不到官方的类，我们自己造一个，骗过驱动程序
class FakeMotor:
    def __init__(self, id, model):
        self.id = id
        self.model = model
    
    def __repr__(self):
        return f"FakeMotor(id={self.id}, model='{self.model}')"

# ==========================================
# 3. 配置
# ==========================================
TARGET_PORT = "/dev/ttyACM0"
TARGET_ID = 3

def main():
    print(f"\n>>> 开始诊断 ID {TARGET_ID} 号舵机 (端口: {TARGET_PORT})")
    
    try:
        # 使用伪造的电机对象
        # 只要它有 .id 和 .model 属性，FeetechMotorsBus 就会接受它
        fake_motor = FakeMotor(id=TARGET_ID, model="sts3215")
        
        print(f">>> 正在连接总线 (使用伪装对象: {fake_motor})...")
        
        # 初始化总线
        bus = FeetechMotorsBus(port=TARGET_PORT, motors={TARGET_ID: fake_motor})
        bus.connect()
        
    except Exception as e:
        print(f"\n❌ 连接崩溃: {e}")
        print("提示: 请确认 USB 线已插好，且端口确实是 /dev/ttyACM0")
        return

    print("\n✅ 连接成功！骗过了驱动程序，通信正常！")
    print("========================================")
    print("阶段一: 传感器存活测试 (请用手掰动舵机)")
    print("========================================")
    
    # 尝试关闭力矩
    try:
        bus.write("Torque_Enable", TARGET_ID, 0)
    except:
        pass 

    try:
        for i in range(50): # 持续 5 秒
            try:
                # 读取位置
                pos = bus.read("Present_Position")[TARGET_ID]
                
                # 可视化条
                bar_len = int((pos / 4096) * 20)
                bar = "#" * bar_len + "-" * (20 - bar_len)
                
                print(f"\r位置: {pos:04d} | [{bar}]", end="")
                sys.stdout.flush()
            except Exception as read_err:
                print(f"\r读取错误: {read_err}", end="")
            
            time.sleep(0.1)
            
        print("\n\n========================================")
        print("阶段二: 动力测试 (请确保周围无障碍)")
        print("========================================")
        input(">>> 按 回车键 开始上电测试，按 Ctrl+C 取消...")
        
        print(" -> 上电中 (Locking)...")
        bus.write("Torque_Enable", TARGET_ID, 1)
        time.sleep(1)
        
        current = bus.read("Present_Position")[TARGET_ID]
        target = current + 150
        if target > 4000: target = current - 150
        
        print(f" -> 尝试从 {current} 移动到 {target}...")
        bus.write("Goal_Position", TARGET_ID, target)
        
        for _ in range(10):
            p = bus.read("Present_Position")[TARGET_ID]
            print(f" -> 实时位置: {p}")
            time.sleep(0.2)
            
        print("\n诊断结束。")

    except KeyboardInterrupt:
        print("\n已取消。")
    finally:
        try:
            bus.write("Torque_Enable", TARGET_ID, 0)
            bus.disconnect()
        except:
            pass
        print("连接已关闭。")

if __name__ == "__main__":
    main()
