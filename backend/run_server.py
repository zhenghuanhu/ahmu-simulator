"""
AHMU 仿真器 - Windows 后端启动入口

在 Windows 上显式使用 SelectorEventLoop（asyncio.WindowsSelectorEventLoopPolicy），
与 Linux 默认事件循环保持一致，规避 Proactor 与裸 socket/select 系 API 的兼容差异。

说明:
- 各服务 UDP 收发循环最初使用 loop.sock_recvfrom()/loop.sock_sendto()，但这两个方法
  自 Python 3.8 起已从 asyncio 标准库移除（任何事件循环都不再提供，运行即抛
  AttributeError）；已改用 loop.run_in_executor() 执行阻塞 recvfrom/sendto 替代。
- 必须在 uvicorn 创建事件循环之前调用 set_event_loop_policy; uvicorn 的
  auto_loop_setup(loop="auto") 在无 reload 子进程时不会覆盖已设置的 policy。
"""
import sys
import asyncio

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8443,
    )
