import sys
import os
import time
import rerun as rr
import numpy as np

# ==========================================
# 1. 环境路径修复 (确保能找到 lerobot 库)
# ==========================================
current_dir = os.getcwd()
src_path = os.path.join(current_dir, "src")
if src_path not in sys.path:
    sys.path.insert(0, src_path)

# ==========================================
# 2. 动态导入 LeRobot 核心
# ==========================================
print(">>> 正在加载 LeRobot 库...")
try:
    # 尝试导入工厂函数，用于创建带模型的 Robot 对象
    from lerobot.common.robot_devices.robots.factory import make_robot
    print(" ✅ 成功导入 make_robot")
except ImportError:
    try:
        # 兼容旧版本路径
        from lerobot.robot_devices.robots.factory import make_robot
        print(" ✅ 成功导入 make_robot (旧路径)")
    except ImportError:
        print(" ❌ 无法导入 make_robot，请确保在 lerobot 根目录下运行")
        sys.exit(1)

# ==========================================
# 3. 配置区域 (请根据实际情况修改端口)
# ==========================================
# 注意：根据你之前的日志，你的从臂可能在 ACM0 也可能在 ACM1
# 请先插上从臂，确认端口
ROBOT_PORT = "/dev/ttyACM0"  
ROBOT_TYPE = "so100" # SO-101 使用 SO-100 的 3D 模型

def main():
    # 1. 初始化 Rerun 可视化服务器
    print(f"\n>>> 正在启动 3D 可视化引擎 (Rerun)...")
    rr.init("so101_digital_twin", spawn=True)

    # 2. 连接机械臂
    print(f">>> 正在连接机械臂 (端口: {ROBOT_PORT})...")
    try:
        # 使用 make_robot 是关键，因为它会自动读取 URDF 模型文件
        robot = make_robot(
            ROBOT_TYPE,
            overrides={
                "type": "so101", 
                "port": ROBOT_PORT,
                "cameras": {} # 不使用摄像头，专注于 3D 模型
            }
        )
        robot.connect()
        print("✅ 机械臂连接成功！")
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        print("提示: 请检查端口是否正确 (可能是 /dev/ttyACM1 ?)")
        return

    # 3. 核心步骤：注册 3D 模型
    # 这一步如果不做，你看到的就全是波形图！
    print(">>> 正在加载 URDF 3D 模型...")
    
    # 获取第一帧数据
    obs = robot.get_observation()
    # 强制记录一次模型结构
    # name="world/robot" 告诉 Rerun 这是一个空间物体
    robot.visualizer.log_robot(obs, name="world/robot")

    print("\n🚀 数字孪生已启动！")
    print("------------------------------------------------")
    print("!!! 如果屏幕上只显示曲线图，请务必执行以下操作 !!!")
    print("1. 在 Rerun 窗口左侧面板，点击 'Blueprint'")
    print("2. 找到 '3D View' 或 'Spatial' 并点击它")
    print("3. 或者点击顶部的 'Reset View' 按钮")
    print("------------------------------------------------")
    print("正在同步动作... (按 Ctrl+C 退出)")

    try:
        while True:
            # 1. 读取真实机械臂的关节角度
            observation = robot.get_observation()
            
            # 2. 将角度同步给虚拟模型
            # 这行代码会驱动 Rerun 里的 3D 模型动起来
            robot.visualizer.log_robot(observation, name="world/robot")
            
            # 保持 30Hz 刷新率
            time.sleep(1/30)

    except KeyboardInterrupt:
        print("\n正在停止...")
    finally:
        robot.disconnect()
        print("已断开连接")

if __name__ == "__main__":
    main()

