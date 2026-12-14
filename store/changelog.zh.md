基于上游 __UPSTREAM__ 的懒猫微服打包版 __VERSION__。

· 容器内集成并启动私有 Avahi 与 D-Bus，支持 mDNS 自动发现同一局域网内的 Apple TV（启用 ZEROCONF）
· 保留手动输入 IP、原有数据目录及全部侧载和续签功能
· 未修改上游应用源码；定制仅为容器内 mDNS 运行环境（见仓库 packaging/）
· CI 已验证：D-Bus socket、Avahi 启动、首页与 /api/scan/wireless 接口正常

若局域网禁止组播或开启 AP 隔离，自动发现可能无结果，请改用手动输入 IP。