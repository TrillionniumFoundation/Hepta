# 下一片资源模块：f15 → f37

建议下一最小源码单元为原编译器的 f15 → f37：两个原函数、两个基本块、76条操作、一次真实调用。新增能力是多对象模块路径的资源签名准入、HIA发码和HIA链接，不是把原本已为HIA的函数正文重新宣称迁移。该片不关闭f47；现有v1–v4仍保持标量拒绝。

## 原始依据与零执行边界

只读基础是c6731872ef49825d557d4126a0d04dedd4c7613d/tree5b4e43752c5df3e0246125798b5bf85455c8dc5a，其父9f76ded83401d8cb798e38eab6f9e466b3ed4882。原编译器全文见 [selfhost.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/c6731872ef49825d557d4126a0d04dedd4c7613d/examples/hia_bootstrap/selfhost.hepta)，Git87bcf08aeec70fb62379ad18ec1e7d7169167685，466227 B/SHAafe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76。

完整两个函数原字节、f47的14个函数全文/闭包，以及13段有原文件身份的ABI/validator摘录，已封Hepta72c924d99fa7694ccf8d6de347a811c346035f4e（66286 B/SHA4af948721aded0bb64d6438cbf1e55f6ca188aad14f85dbddfce993f3b7ca826），create+全文GET一致。计数来自纯V8对原ASCII文本的fn/block/op/call库存，不是AST/Core重新准入/生成/执行。

f15原span offset134648/678 B，SHA0cd70d4d20d3e9fc0b2ac0dc1d60e53c6094b6d0db464d46a57f0ff1b1fabba9；签名(mutbuf)→u64。f37原span offset199324/2170 B，SHA3898922bbb7b9025a33deaae6b28c367151a04a79f3ee395c94b695fb2c14b99；签名(mutbuf,u64)→u64。两者均声明read/write/trap（mask14），正文0store。不得因实际只读就删write声明。

packet v4最终62cc5e75402f26ad3c9d12afa095aca482ced7ee已由Root发布审阅源码42342a19b03aa5d442a12023dd9697ab581f7e3e/treee6a19053ba3c6d8140f3fb4e00e091389b6312e3；它仍未生成/测试。本资源片尚无新实现/profile产物/资格，0AST、0生成/loader/compiler/Source/native/cold/solver/h/refs/CI。

## 选择理由

在具有资源参数、且自身单块并含真实调用的原函数中，f15是唯一两函数/两块的闭包；f55闭包三块但已经需要store/f36，f28/f29通过f110/f35引入分支与写入。f15由f5/f6/f14/f16/f95实际调用；f37也是f47和f121的依赖。

f15读mutbuf[72]，算4096+320*byte+40，调用f37读取该处8个小端字节，再按u64 wrap算(value+2)*16+576。此公式只作为将来独立oracle，不是执行证据。f37七次移位量为8…56；原int.shl.checked只检查count<width，结果按位宽wrap，不是检查左移结果溢出。

## 最小实现依赖

| 层 | 已有事实 | 新片必须实现 | 原拒绝保留 |
|---|---|---|---|
| 内部ABI | function_start/copy_argument已复制type6..9的16B两word；mutbuf=7 | 新profile完整准入pointer+length，同一descriptor跨原f15→f37；两word参与实际执行 | 旧v1–v4资源仍拒绝；不能把word0冒充scalar |
| 类型/效果 | helper22Q含16参数、结果和effect；typed namespace精确匹配 | 新显式namespace/type7和HIA最终import/export匹配，mask14原样 | type6/7、arity/result/effect错配、旧namespace混接 |
| 来源/借用 | 两函数各一个原mutbuf、无resource输出或loan | 每函数最多一原借用视图，其他输入及返回标量；HIA证明调用只传原descriptor | alloc/owner/chain/借用产生/别名构造/returned loan/drop/store/CFG/recursion |
| 指令 | 整编译器已有原语义 | 复用HIA wrap-cast、mutbuf+usize→u8 load、checked shift；load在加指针/访问前做unsigned index<length | 错类型/OOB实际访问/改变checked-shift语义 |
| 效果 | load需10、checked shift需8、原声明14 | 每条新资源指令及call在HIA检查覆盖；callee完整mask仍进symbol | 擦掉write、caller覆盖不足、import或export mask不同 |
| 对外入口 | validate_exports/export_wrapper标量only；publicbuild零参 | 明确新受检borrowed-entry adapter或internal-slot observer；完整u64结果 | 不拿旧scalar observer或零参启动桩当mutbuf ABI |
| 来源闭合 | 固定graph/object/linker身份与原真实body | 真f15对象undefined typed f37/PLT32，真callee definition，HIA linker解析且E8可对账 | 假import body、host回调、任意外部ELF、hosted fallback |

现有tests/test_hia_native_byte_abi.py的canary/extent/null/address-wrap场景可参考，但走hia_program_native另一条机器码路径；其公开borrowed wrapper也不能直接当两个u64结果函数的完整入口。内部pair ABI存在，不等于外部入口资格存在。

## 七个尚未覆盖的直接caller

| caller | 自身blocks | 直接f96/f98调用 | 闭包functions / blocks | 自身缺的指令（相对helper-v2） |
|---|---:|---|---:|---|
| f6 | 62 | f96, f96 | 87 / 876 | compare.gt, compare.ne, compare.lt, int.cast, buffer.load, buffer.store |
| f7 | 57 | f96, f96 | 22 / 150 | compare.ne, compare.lt, compare.gt |
| f47 | 9 | f98 | 14 / 55 | compare.ne |
| f93 | 16 | f98 | 23 / 213 | int.cast, buffer.load, compare.ne |
| f95 | 22 | f98 | 25 / 120 | compare.ne, int.cast, buffer.load, compare.gt, compare.lt |
| f100 | 23 | f96 | 22 / 211 | compare.ne, int.shl.checked, compare.gt, compare.lt |
| f121 | 21 | f98, f98 | 10 / 47 | int.cast, buffer.load, compare.lt, compare.gt |

七caller都含readbuf/mutbuf；加f98本身，共8函数中11个直接helper call sites。f47自身9块最少，但不是跨过程闭包最少：f121有21块、闭包10函数/47块，少于f47的14/55。不能将f47说成所有指标下最小。

## f47精确依赖表

闭包335操作、39call sites、21branch/13jump/21ret；以下事实不代表任何新运行通过。

| 函数 | blocks | 直接依赖（去重） | 未闭合点 |
|---|---:|---|---|
| f9 | 13 | f35, f37, f39 | 13块；compare.ne/cast/load；f35/f37/f39调用 |
| f17 | 1 | f20 | 两mutbuf；f20→f45未闭合 |
| f20 | 1 | f25, f24 | 两mutbuf；f25与f24→f45依赖 |
| f24 | 1 | f45 | 两mutbuf；f45 |
| f25 | 5 | f39, f38 | 5块；cast/load/store/compare.gt |
| f35 | 3 | f39, f38 | 3块；资源块参数/分支合流；f39读与f38写 |
| f37 | 1 | — | 单块借用读；cast/load/checked shift |
| f38 | 1 | — | 单块借用写；store/cast/checked right shift |
| f39 | 1 | — | 单块借用读；cast/load/checked shift |
| f45 | 14 | f39, f25, f45, f38 | 14块；资源循环/buffer.len/store/compare.lt/受检尾自调用 |
| f47 | 9 | f98, f37, f9, f110, f17, f25 | 9块；两mutbuf/compare.ne/资源边传递及整个闭包 |
| f96 | 1 | — | 标量片；新树仍须独立资格 |
| f98 | 1 | f96 | 真实标量f98→f96；不覆盖资源caller |
| f110 | 3 | f35 | 3块；mutbuf分支；f35 |

f45在b10自调用后直接返回同一结果，并另有CFG循环。原整编译器已支持受检直接尾自调用：参数两word全部暂存后再覆盖入口参数，保留原frame/result pointer，跳到原entry而非增加栈帧；原拒绝的是一般递归环。当前module_instruction则明确x==current拒绝、只收单块。后续不能只删这一拒绝，必须恢复原tail条件、资源块参数/合流检查和jump relocation。

可以先做本片读取/真实call，再f38/f39和f35三块分支，再f25/f9，最后f45循环/tail-self与完整f47；f121为另一条较小闭包，但需f36写入与f112/f113控制流。该顺序是依赖规划，不能新增或改名资格来替代实际闭合。

## 容量与不可转签的证据

原125函数/1470块/8136操作，对照原128/1536/8192，总余量仅3函数/66块/56操作。新producer必须经过它自己的原官方容量检查；未生成前不能据静态原body数保证它能编译。f47的14/55/335本身低于总限，当前首阻断是资源ABI/CFG/语义，并非提高常数能解决。

| 原证据 | 不能借作 |
|---|---|
| 原whole-compiler cold/Native | 新resource module producer及拆分后caller的同源生成/机器码资格 |
| helper-v2或packet-v4静态审阅、f96/f98控制定义 | f15/f37资源ABI、f47或七caller实际运行 |
| e06/统一后继metadata | Source/cold/Native执行PASS |
| 旧borrowed-byte emitter与外部ABI控制 | 新HIA object producer/linker/wrapper来源或执行证据 |
| 旧ARM设备结果 | Linux x86-64多对象资源片 |

本报告不建新qualification、不提高原compiler20s、owned full-width child2s、Source/cold/Native owner/cleanup/EOF上限；实际newsource、生成产品、cold和owner身份仍null。

## 原正负例与新片必要区分

原tests/test_hia_scalar_modules_native.py当前47272 B/Git7404e70e616a1671725a153d4dda050aa096a0d0保留：128/129单object、跨两对象129真实definition、16个不同u64实参顺序/17拒绝、full-u64、typed namespace、ambient与暖态来源、24个Path/文本边界负例，不删除原方法或缩分母。

原helper测试26147 B/Gita8ae79b4c3b616dcd3a73557e96869fa600553b2保留：真实f98/f96、原效果声明/错配/caller覆盖不足、v1 namespace拒绝、unsigned高位比较、bool/select两分支和实际entry/暖态来源。原前端测试15123 B/Gitb55a26caf35a837ee0f46f8d68407f8ecec6bfef的无fallback/compiler/schema/warm custody继续保留。上述actual c673三文件已独立GET核SHA；没有运行。

packet v4的test_actual_f47_dependency_assembly_remains_rejected_by_helper_object及完整原f47/source/输出不发布负例保持。新profile不得把旧profile偷偷改成资源可执行。

将来实施本片的必要控制：

1. 原f15/f37全文逐字保留，两真实对象、undefined typed f37/PLT32及链接E8；真实调用返回完整64位，独立按原输入bytes算期望，不只看exit低8位/计数。
2. 固定同一首地址只变length：最后完整8字节与短1字节区分成功/原受控trap；输入前后canary保持，证明pointer和length两word真实生效且无store。
3. 高位/小端顺序/u64 wrap；checked shift count63与64区分合法运行和原trap，不能把结果高位wrap误判为错。
4. type7对type6、arity/result、mask14对mask10、新旧namespace、caller效果不足的真实拒绝；失败原输出原样保留。
5. v1–v4仍拒本片与f47；新只读片也拒store、owner/borrow创建、资源返回、CFG、tail-self和一般递归。负例不得通过host回调或fake import body绕开。

这些是行为要求而不是已写/已运行测试数量。Verifier独立审阅正在进行；没有回执或运行结果时不预填通过。唯一新写内容是本说明与原始源码事实包。
