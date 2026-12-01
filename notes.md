# 过程笔记：坑与决定

记在这里的东西，是为了下次遇到同类问题时不用重新踩一遍。

## 坑

1. **Notebook 中文乱码**
   报 `Glyph missing from current font`，图里中文变成方块。修法放在最前面的 cell：
   ```python
   from matplotlib import font_manager
   font_manager.fontManager.addfont('C:/Windows/Fonts/msyh.ttc')
   plt.rcParams['font.family'] = 'Microsoft YaHei'
   plt.rcParams['axes.unicode_minus'] = False
   ```

2. **同样本自比**
   `proportions_ztest([x, x], [n, n])` 把同一份样本和自己比，z 恒为 0、p 恒为 1，第一类错误永远是 0%。模拟第一类错误必须**独立再采一组**同分布样本。

3. **用观测效应量反推样本量**
   会低估所需样本（winner's curse）：观测到的效应本身带噪声，恰好被放大的那次实验会让人以为效应很大。样本量应事前按业务 MDE 算。

4. **SRM 的判据要用相对偏差**
   44,700 vs 45,489，占总人数 0.87%，但相对期望人数（45,094.5）是 **1.75%**，超过 1% 阈值 → 应告警。只看“占总人数比例”会漏判。

5. **Jupyter 误删 cell**
   未保存时先 `Ctrl+Z` 撤销（命令模式下），别点 Revert，也别急着保存。平时每做完一块 `Ctrl+S`。

6. **Notebook 批量执行**
   用 `nbclient` 可以无界面重跑整个 notebook 并保留输出；`%matplotlib inline` 下 `plt.show()` 会正常渲染进 notebook 输出。

## 决定

- 留存比较用**两比例 z 检验 + Newcombe 置信区间**，不用 t 检验（比例不是正态连续变量）
- 游戏轮数用 **Mann-Whitney U**，不用 t 检验（严重右偏、长尾，均值不可靠）
- 分布图截断到 **P99** 便于观察形状，但统计量表用全量，报告中要写明这个不一致
- 结论要区分“显著为负”和“证据不足”——1 日留存不显著是样本量不足，不能写成“无差异”
