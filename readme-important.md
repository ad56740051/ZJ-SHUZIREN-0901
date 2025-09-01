# 数字人项目视频聊天功能修复规则

## 项目概述
这是一个集成了数字人文本聊天，视频聊天和屏幕共享聊天功能的项目，采用单端口(8010) aiohttp服务器架构：

### 核心架构
- **单前端页面**: `web/page-asr-new.html` - 集成数字人、文本聊天、视频聊天、屏幕共享
- **单后端服务**: `app.py` - 基于aiohttp的WebRTC数字人 + Gemini视频聊天
- **统一端口**: 8010端口处理所有功能
- **双模式运行**: 数字人模式 + 视频聊天模式，无模式切换

### 主要组件
- 主数字人系统 (WebRTC + TTS + 唇同步)
- AI视频聊天系统 (Gemini多模态API)
- 语音识别和TTS系统
- WebRTC实时视频流处理

## 重要澄清：AI-video-chat独立项目状态

### AI-video-chat独立项目 ✅ (完全正常)
**独立运行路径**: `AI-video-chat/backend/`
**启动命令**: `cd AI-video-chat/backend && python app.py`
**运行端口**: 8000端口
**技术栈**: FastAPI + WebSocket + EdgeTTS
**功能状态**: 
- ✅ 视频聊天功能完全正常
- ✅ 摄像头和麦克风正常启动
- ✅ Gemini API响应正常
- ✅ TTS语音输出正常
- ✅ 屏幕共享功能正常

### 数字人项目整合状态 ❌ (需要修复)
**运行路径**: 主项目根目录
**启动命令**: 双击 `2.webui.bat`
**运行端口**: 8010端口
**技术栈**: aiohttp + WebSocket + 数字人TTS
**功能状态**:
- ✅ 文本聊天功能正常
- ✅ 数字人基础功能正常
- ❌ 视频聊天功能异常
- ❌ 屏幕共享功能异常

## 问题本质重新定义

### 核心问题：TTS系统整合差异
**AI-video-chat使用EdgeTTS**:
```
Gemini响应 → EdgeTTS → 音频数据 → 前端播放
```

**数字人项目需要数字人TTS**:
```
Gemini响应 → 文本 → 数字人TTS → 唇同步驱动
```

**重要澄清**: 数字人系统本身支持在线EdgeTTS和本地EdgeTTS，但视频聊天功能需要的是数字人TTS系统来驱动唇同步

### 关键差异分析

#### 1. TTS系统差异 (最高优先级)
- **AI-video-chat**: 使用 `edge_tts` 直接生成音频并发送给前端
- **数字人项目**: 必须使用数字人TTS系统 (`nerfreals[sessionid].put_msg_txt()`) 来驱动唇同步
- **数字人系统TTS能力**: 支持在线EdgeTTS、本地EdgeTTS，但视频聊天需要数字人TTS来驱动唇同步
- **数字人系统TTS能力**: 支持在线EdgeTTS、本地EdgeTTS，但视频聊天需要数字人TTS来驱动唇同步

#### 2. 响应解析差异 (已发现并修复)
- **AI-video-chat**: 正确解析 `serverContent.modelTurn.parts` 结构
- **数字人项目**: 之前错误解析 `content.parts` 结构 (已修复)

#### 3. 架构集成差异
- **AI-video-chat**: 独立FastAPI服务，完整的WebSocket处理
- **数字人项目**: 集成到aiohttp服务，需要与数字人系统协调

## 当前问题分析
根据用户反馈和AI-video-chat独立项目验证，视频聊天功能存在以下问题：
1. 前端点击视频聊天后，摄像头和麦克风正常启动
2. 但是当用户对着麦克风说话后，后台日志没有任何Gemini API的文本回复
3. 因为上面的问题导致数字人没有收到Gemini API的文本回复无法进行TTS语音输出和唇同步
4. Gemini API已配置但功能异常
5. 同理当点击屏幕共享按钮后，屏幕共享功能可以正常开启，但是当用麦克风进行说话的时候，
后台没有收到Gemini API的文本回复导致数字人无法进行TTS语音输出和唇同步。

## 问题根本原因分析

### 1. Gemini响应解析错误 (已修复)
**问题**: 数字人项目错误解析Gemini API响应结构
**根本原因**:
- 数字人项目使用错误的响应解析逻辑 (`content.parts`)
- AI-video-chat项目使用正确的解析逻辑 (`serverContent.modelTurn.parts`)
- 导致无法提取文本内容，无法触发数字人TTS

### 2. 音频处理流程断裂
**问题**: 前端音频捕获正常，但后端Gemini API无法接收音频数据
**根本原因**:
- 前端 `video-manager.js` 中的音频捕获逻辑存在缺陷
- WebSocket音频消息类型 `audio` 被后端拒绝处理
- Gemini连接建立时机与音频发送时机不匹配

### 3. WebSocket协议不匹配
**问题**: 前端发送 `audio` 类型消息，但后端只处理 `image` 类型
**根本原因**:
- 后端 `app.py` 第480-579行的WebSocket处理逻辑中，`audio` 类型被列为禁止类型
- 前端 `websocket-client.js` 发送音频数据，但后端 `handle_audio` 函数未被正确调用

### 4. Gemini连接状态管理问题
**问题**: Gemini连接建立后，音频数据无法正确发送
**根本原因**:
- 音频发送循环等待Gemini连接，但连接状态检查逻辑有缺陷
- 音频队列管理不当，导致音频数据丢失

## 核心修复规则

### 1. Gemini响应解析修复 (最高优先级 - 已修复)
**问题**: 数字人项目无法正确解析Gemini API响应
**解决方案**: 
- 参考AI-video-chat项目的正确解析逻辑
- 修复 `gemini/connection.py` 中的 `receive()` 方法
- 使用正确的响应结构 `serverContent.modelTurn.parts`

**修复状态**: ✅ 已完成
**关键修复点**:
```python
# gemini/connection.py - 修复后的响应解析
server_content = response_data.get("serverContent", {})
if "modelTurn" in server_content:
    parts = server_content["modelTurn"].get("parts", [])
elif "parts" in server_content:
    parts = server_content["parts"]
for part in parts:
    if "text" in part:
        text_data = part["text"]
        return text_data
```

### 2. 数字人TTS集成修复 (最高优先级)
**问题**: 确保Gemini响应正确传递给数字人TTS系统
**解决方案**:
- 验证 `text_receiver_loop` 中的文本传递逻辑
- 确保 `nerfreals[sessionid].put_msg_txt()` 正确调用
- 验证sessionid传递和验证机制

**关键修复点**:
```python
# app.py text_receiver_loop中确保正确调用数字人TTS
if sessionid is not None and sessionid in nerfreals:
    try:
        nerfreals[sessionid].put_msg_txt(response)
        logger.info(f"Text sent to digital human for {client_id}, session {sessionid}: {response[:50]}...")
    except Exception as tts_error:
        logger.error(f"Failed to send text to digital human for {client_id}, session {sessionid}: {tts_error}")
```

### 3. 音频处理流程修复
**问题**: 音频数据无法正确传输到Gemini API
**解决方案**:
- 修复前端音频捕获格式为16kHz PCM
- 修复后端WebSocket音频消息处理逻辑
- 确保Gemini音频发送功能正常工作

**关键修复点**:
```python
# app.py WebSocket处理中允许audio类型消息
if msg_type in ['config', 'image', 'audio', 'control', 'ping', 'session_update']:
    # 处理音频消息
    if msg_type == 'audio':
        await handle_audio(client_id, msg_data)
```

**关键文件**:
- `web/js/video-manager.js` - 音频捕获逻辑修复
- `web/js/websocket-client.js` - 音频发送逻辑
- `app.py` - WebSocket处理 (第480-579行)
- `gemini/connection.py` - Gemini音频发送

### 4. WebSocket消息类型修复
**问题**: 前端发送的音频消息被后端拒绝
**解决方案**:
- 修改后端WebSocket处理逻辑，允许 `audio` 类型消息
- 确保音频消息正确路由到 `handle_audio` 函数
- 添加音频消息的详细日志记录

**修复代码**:
```python
# 在app.py的websocket_handler中
if msg_type in ['config', 'image', 'audio', 'control', 'ping', 'session_update']:
    if msg_type == 'config':
        await handle_config(client_id, msg_data)
    elif msg_type == 'image':
        await handle_image(client_id, msg_data)
    elif msg_type == 'audio':  # 新增音频处理
        await handle_audio(client_id, msg_data)
    elif msg_type == 'control':
        await handle_control(client_id, msg_data.get('action', ''))
    elif msg_type == 'session_update':
        await handle_session_update(client_id, msg_data.get('sessionid', ''))
```

### 5. Gemini连接和音频发送同步
**问题**: 音频发送时机与Gemini连接状态不匹配
**解决方案**:
- 改进音频发送循环的连接等待逻辑
- 优化音频队列管理，防止数据丢失
- 增加连接状态监控和重试机制

**关键修复点**:
```python
# 在audio_sender_loop中改进连接等待逻辑
while (not conn['gemini'] or not conn['gemini'].is_connected()) and retry_count < max_retries:
    logger.info(f"Waiting for Gemini connection for {client_id}, retry {retry_count + 1}/{max_retries}")
    await asyncio.sleep(0.1)
    retry_count += 1

if conn['gemini'] and conn['gemini'].is_connected():
    logger.info(f"Sending audio to Gemini for {client_id}, length: {len(base64_audio)}")
    await conn['gemini'].send_audio(base64_audio)
    logger.info(f"Audio sent to Gemini for {client_id}")
```

### 6. 前端音频捕获优化
**问题**: 音频捕获可能不稳定或格式不正确
**解决方案**:
- 确保音频捕获格式为16kHz PCM
- 添加音频质量检测和过滤
- 优化音频数据处理流程

**关键修复点**:
```javascript
// 在video-manager.js中确保音频格式正确
const audioContext = new (window.AudioContext || window.webkitAudioContext)({
    sampleRate: 16000  // 确保16kHz采样率
});

// 音频数据处理
processAudioData(event) {
    const inputData = event.inputBuffer.getChannelData(0);
    // 确保音频数据格式正确
    const pcmData = new Int16Array(inputData.length);
    for (let i = 0; i < inputData.length; i++) {
        pcmData[i] = Math.max(-32768, Math.min(32767, inputData[i] * 32768));
    }
    const base64Audio = btoa(String.fromCharCode(...new Uint8Array(pcmData.buffer)));
    if (this.onAudioData) {
        this.onAudioData(base64Audio);
    }
}
```

## 调试和测试规则

### 1. 音频调试 (最高优先级)
```javascript
// 在video-manager.js中添加调试日志
console.log('Audio data captured:', base64Audio.length);
console.log('Audio format check:', pcmData.length, 'samples at 16kHz');
console.log('Audio RMS level:', rms.toFixed(6));
```

```python
# 在app.py的WebSocket处理中添加详细日志
print(f"Received audio data length: {len(audio_data)}")
print(f"Audio message type: {msg_type}")
print(f"Gemini connection status: {conn['gemini'].is_connected() if conn['gemini'] else 'None'}")
```

### 2. WebSocket调试
```javascript
// 在websocket-client.js中添加状态监控
this.websocket.onmessage = (event) => {
  console.log('Received message:', event.data);
  // ... 处理逻辑
};

sendAudio(base64Audio) {
    console.log(`Sending audio data: ${base64Audio.length} bytes`);
    this.websocket.send(JSON.stringify({
        type: 'audio',
        data: base64Audio
    }));
}
```

### 3. 后端调试
```python
# 在app.py的WebSocket处理中添加详细日志
print(f"Received audio data length: {len(audio_data)}")
print(f"Gemini response: {response}")
print(f"Audio queue size: {queue.qsize()}")
```

### 4. 数字人TTS调试
```python
# 在text_receiver_loop中添加详细日志
logger.info(f"Gemini response received: {response[:100]}...")
logger.info(f"Session ID: {sessionid}, nerfreals keys: {list(nerfreals.keys())}")
if sessionid in nerfreals:
    logger.info(f"Calling put_msg_txt for session {sessionid}")
    nerfreals[sessionid].put_msg_txt(response)
    logger.info(f"put_msg_txt completed for session {sessionid}")
```

## 修复优先级

### 高优先级 (立即修复)
1. **Gemini响应解析修复** - ✅ 已完成，验证效果
2. **数字人TTS集成验证** - 确保文本正确传递给数字人系统
3. **WebSocket音频消息处理** - 修复后端拒绝audio类型消息的问题
4. **音频数据传输验证** - 确保音频从前端正确发送到后端

### 中优先级 (功能完善)
1. **音频捕获格式优化** - 确保16kHz PCM格式正确
2. **错误处理和重连机制** - 提高系统稳定性
3. **性能优化** - 减少延迟和资源占用

### 低优先级 (优化改进)
1. **用户体验改进** - 添加状态指示和反馈
2. **代码重构** - 提高可维护性
3. **文档完善** - 更新使用说明

## 验证步骤

### 1. 基础功能验证 (必须通过)
- [ ] 双击 `2.webui.bat` 成功启动系统
- [ ] 后台服务完全加载 (约30-60秒)
- [ ] 访问 `http://127.0.0.1:8010/web/page-asr-new.html` 页面正常
- [ ] 勾选"使用STUN"选项
- [ ] 点击【开始连接】按钮成功
- [ ] 数字人正常显示在前端
- [ ] 文本聊天功能正常工作 (后台可见聊天记录)

### 2. 视频聊天功能验证 (问题所在)
- [ ] 点击【视频聊天】按钮
- [ ] 摄像头和麦克风权限获取成功
- [ ] 视频预览正常显示
- [ ] WebSocket连接建立 (端口8010)
- [ ] Gemini API连接成功
- [ ] **音频数据正确捕获 (16kHz PCM)**
- [ ] **音频数据正确传输 (WebSocket audio类型)**
- [ ] **Gemini接收音频数据并返回文本响应**
- [ ] **数字人收到文本响应并进行TTS语音输出**
- [ ] **数字人唇同步正常驱动**

### 3. 屏幕共享功能验证
- [ ] 点击【屏幕共享】按钮
- [ ] 屏幕共享权限获取成功
- [ ] 屏幕内容正常显示
- [ ] **麦克风音频捕获和传输正常**
- [ ] **Gemini接收音频数据并返回文本响应**
- [ ] **数字人收到文本响应并进行TTS语音输出**
- [ ] **数字人唇同步正常驱动**

## 问题复现流程

### 当前问题现象
1. ✅ 双击 `2.webui.bat` 启动系统正常
2. ✅ 访问 `http://127.0.0.1:8010/web/page-asr-new.html` 正常
3. ✅ 勾选STUN并点击【开始连接】正常
4. ✅ 数字人正常显示
5. ✅ 文本聊天功能正常 (后台可见聊天记录)
6. ❌ 点击【视频聊天】或【屏幕共享】后:
   - ✅ 摄像头/屏幕共享正常启动
   - ✅ 麦克风权限获取正常
   - ❌ **用户说话后后台无Gemini API文本回复**
   - ❌ **数字人无TTS语音输出和唇同步**

### 问题定位重点
- **文本聊天正常** → 说明数字人系统、TTS、WebRTC都正常工作
- **视频聊天异常** → 问题集中在音频数据传输到Gemini API的环节
- **后台无日志** → 说明音频数据根本没有到达Gemini API
- **AI-video-chat独立正常** → 说明Gemini API和前端音频捕获都正常

## 常见问题解决

### 1. 音频无响应 (最高优先级)
**检查点**:
- 麦克风权限是否获取
- 音频格式是否正确 (16kHz PCM)
- WebSocket连接是否正常 (端口8010)
- 后端是否处理audio类型消息
- Gemini API密钥是否有效

**调试步骤**:
1. 检查浏览器控制台是否有音频权限错误
2. 验证 `video-manager.js` 中的音频捕获是否正常
3. 检查 `websocket-client.js` 中的音频发送是否成功
4. 查看后端 `app.py` 是否收到audio类型消息

### 2. 无文本回复
**检查点**:
- Gemini连接是否建立
- 音频数据是否发送成功
- 响应解析是否正确 (已修复)
- 系统提示词是否配置

**调试步骤**:
1. 检查Gemini API密钥是否在 `app.py` 第20行正确设置
2. 验证 `gemini/connection.py` 中的连接状态
3. 查看 `audio_sender_loop` 中的音频发送日志
4. 检查 `text_receiver_loop` 中的响应接收

### 3. 数字人无语音输出
**检查点**:
- TTS服务是否正常
- 音频播放是否正常
- 数字人系统是否集成
- 音频格式是否兼容

**调试步骤**:
1. 确认文本聊天功能正常 (说明TTS工作正常)
2. 检查 `text_receiver_loop` 中是否正确调用 `nerfreals[sessionid].put_msg_txt()`
3. 验证sessionid是否正确传递
4. 查看数字人系统是否收到文本输入

### 4. 系统启动问题
**检查点**:
- `2.webui.bat` 是否正常执行
- 8010端口是否被占用
- Python环境是否正确
- 依赖包是否完整安装

**调试步骤**:
1. 检查 `2.webui.bat` 文件内容是否正确
2. 验证Python版本和依赖包
3. 查看启动日志是否有错误
4. 确认端口8010未被其他程序占用

## 代码质量标准

### 1. 错误处理
- 所有异步操作必须有异常处理
- 网络请求必须有超时设置
- 资源释放必须在finally块中执行

### 2. 日志记录
- 关键操作必须有日志记录
- 错误信息必须包含上下文
- 性能关键点必须有时间记录

### 3. 代码注释
- 复杂逻辑必须有注释说明
- API接口必须有文档说明
- 配置项必须有说明注释

## 部署和运行

### 1. 环境要求
- Python 3.8+
- 必要的Python包 (见requirements.txt)
- 有效的Gemini API密钥

### 2. 启动顺序 (用户实际操作流程)
1. **启动数字人系统**: 双击 `2.webui.bat` 文件
2. **等待后台加载**: 等待所有服务完全启动 (约30-60秒)
3. **访问前端页面**: 打开浏览器访问 `http://127.0.0.1:8010/web/page-asr-new.html`
4. **配置数字人**: 
   - 勾选"使用STUN"选项
   - 点击【开始连接】按钮
   - 等待数字人正常显示在前端
5. **测试基础功能**: 验证文本聊天功能正常工作 (可在后台看到聊天记录)
6. **测试视频聊天**: 点击【视频聊天】或【屏幕共享】按钮进行测试

### 3. 监控要点
- 检查8010端口占用
- 监控WebSocket连接状态
- 观察Gemini API调用频率
- 检查系统资源使用情况
- 验证数字人正常显示和文本聊天功能

## 维护和更新

### 1. 定期检查
- API密钥有效性
- 依赖包版本更新
- 系统性能监控
- 错误日志分析

### 2. 备份策略
- 配置文件备份
- 代码版本控制
- 数据库备份 (如有)
- 模型文件备份

### 3. 更新流程
- 测试环境验证
- 分阶段部署
- 回滚计划准备
- 用户通知机制

## 参考项目：AI-video-chat

### 项目位置
- **路径**: `AI-video-chat/`
- **后端**: `AI-video-chat/backend/`
- **前端**: `AI-video-chat/frontend/`

### 独立运行验证
```bash
cd AI-video-chat/backend
python app.py
# 访问 http://127.0.0.1:8000
```

### 功能状态
- ✅ 视频聊天功能完全正常
- ✅ 摄像头和麦克风正常启动
- ✅ Gemini API响应正常
- ✅ TTS语音输出正常
- ✅ 屏幕共享功能正常

### 技术参考
- **WebSocket处理**: `AI-video-chat/backend/routes/websocket.py`
- **Gemini连接**: `AI-video-chat/backend/gemini/client.py`
- **前端实现**: `AI-video-chat/frontend/`

### 关键差异
- **TTS系统**: AI-video-chat使用EdgeTTS，数字人项目使用数字人TTS
- **响应解析**: AI-video-chat使用正确的响应结构
- **架构**: AI-video-chat独立FastAPI，数字人项目集成aiohttp
