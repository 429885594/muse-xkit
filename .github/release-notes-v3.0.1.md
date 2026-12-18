muse-xkit v3.0 发布

给 Muse 装上之后，读 X 这件事变了：不用 API 密钥、不用账号 cookie，十五条命令全部结构化输出，Agent 不用再解析文本。

1. 全结构化输出
十五条命令统一 --json 信封，schema_version、command、ok、channel、elapsed_seconds 齐全。失败时 stdout 仍是可解析 JSON，退出码不变，通道行走 stderr 不污染数据。

2. MCP 十五工具全结构化
全部工具支持 json:true，回 structuredContent 并声明 outputSchema。Claude Code、Codex、Cursor 都能直接挂，零依赖，Python 标准库手写 JSON-RPC。

3. 搜索更快、腿更多
hedged deadline 加 FxEmbed 腿并行，搜索中位耗时 29.1 秒降到 19.1 秒。七腿并行合并，Nitter、SearXNG、DDG、Startpage、Tavily、You、Exa，哪条死了自动落下一条。

4. 免登录只读
读帖、评论、时间线、搜索、趋势、热榜全走公开通道，不碰账号不存 cookie。Python 3.9+ 标准库零依赖，pip install 就能装，离线测试 141/141 全过。

边界说清：公开通道有天花板，私密账号和登录后才看得到的内容读不了，搜索索引腿不是实时，出口被限流时靠回退链兜底。v3.0.1 修了 search/status 信封 channel 为空的小瑕疵。

仓库在下面 👇
github.com/Jonnyhlkw/muse-xkit
