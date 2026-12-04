# 工具接口

运行时环境预设 `SR_REPLICA_PYTHON`、`SR_REPLICA_SCRIPT`、`SR_REPLICA_INPUT` 和 `SR_REPLICA_RECORDS`。使用 `"$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" --input "$SR_REPLICA_INPUT" --records "$SR_REPLICA_RECORDS" COMMAND`。

- `open` 记录 `statistics_analysis`、`relationship_analysis` 和 `read_skill` 的开场反馈。
- `open --objective scaled_mse` 使用完整验证集上的 `mean(((prediction-y)/(s+abs(y)))**2)` 排序，`s` 是所有非零训练目标绝对值的中位数。零常数目标使用 `s=1`。
- `open --objective precision_mse` 适用于原始存储精度为 float32 的观测。若领先公式和已评分短式均满足训练与验证误差上限 `(2*eps_float32)**2`，并且各加减项只相差领先公式中带近零拟合系数的项，则选择该短式。
- `probe` 在归一化选式模式的开场运行一次。固定抽取最多 768 条训练数据，在最多八个变量上比较平方差、带符号幂、二次关系的根分支、周期差分、带常数项的倒数、乘积幂、线性组合及反双曲关系。最多六个候选交给原生工具评分，登记时使用一个工具批次。
- 当变量说明标注时间、状态及变化率时，`probe` 还使用训练数据搜索少量状态项、状态交互与时间指数调制。联合评分各个可计算的原目标公式。六个名额中最多三个给这些候选，所有公式进入同一候选库。
- `schema` 列出九个工具的原生参数。添加工具名只查看指定工具。
- `step -` 从标准输入接收当前轮的 JSON 并返回每项反馈和候选前沿。`step request.json` 支持已保存的请求。两种方式都记录同样的工具参数和结果。
- `status` 显示当前轮数、下一轮、候选前沿和结束状态。`finalize` 保存原生排序结果和选定公式的完整精度来源。

请求包含连续的 `round`、说明数据证据的 `hypothesis`，以及元素为 `{"name": "工具名", "params": {}}` 的 `calls` 列表。一次提交一轮。用 `step -` 时传入完整 JSON 并关闭标准输入，例如 `printf '%s\n' 'JSON' | ... step -`。宿主使用交互式会话时，可保存请求文件并调用 `step request.json`。轮内所有工具返回后才写入轮次记录。将可直接评分的公式单独登记，并等待 `step` 返回后再运行耗时搜索。一次等待尽量覆盖该工具的运行时间。

短诊断把 Python 正文放在同一轮 `code_executor` 请求的 `program` 参数里。已存在的程序可用 `program_file` 指向当前工作目录中的文件。程序通过标准输入读取变量到数组的 JSON 映射，输出观察。记录同时保存程序正文及 SHA256。短诊断可设置 `timeout_seconds` 为 25。逐项增加学到的组合量，降低单次计算时间。工具的原生参数以 `schema` 为准。

开场结果保存为 `opening.json`，每轮的工具响应保存在 `rounds/`，最终结果为 `result.json`。要将工具找到的式子代回目标时，从该轮 JSON 的 `calls[].result` 读取完整公式与变换参数，优先使用已登记候选的 `full_precision_formula`。检查记录中的工具错误和原生候选资格。终态并列保存原生展示字符串和完整精度公式。
