###############################################################################
#  Copyright (C) 2024 LiveTalking@lipku https://github.com/lipku/LiveTalking
#  email: lipku@foxmail.com
# 
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  
#       http://www.apache.org/licenses/LICENSE-2.0
# 
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
###############################################################################

# Configure Gemini API Key
import os
os.environ["GEMINI_API_KEY"] = "AIzaSyCGJ0OR5UXuStyD8UxeAZrMjvblRihPdhA"

# server.py
from flask import Flask, render_template,send_from_directory,request, jsonify
from flask_sockets import Sockets
import base64
import time
import json
#import gevent
#from gevent import pywsgi
#from geventwebsocket.handler import WebSocketHandler
import os
import re
import numpy as np
from threading import Thread,Event
#import multiprocessing
import torch.multiprocessing as mp

from aiohttp import web
import aiohttp
import aiohttp_cors
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.rtcrtpsender import RTCRtpSender
from webrtc import HumanPlayer
from gemini.connection import GeminiConnection

import argparse
import random

import shutil
import asyncio
import torch
from logger import logger


app = Flask(__name__)
#sockets = Sockets(app)
nerfreals = {}
opt = None
model = None
avatar = None

# Global state for Gemini video chat connections
connections = {}  # {client_id: {'gemini': GeminiConnection, 'sessionid': int, 'queues': {'image': Queue}}}


# def llm_response(message):
#    from llm.LLM import LLM
#     # llm = LLM().init_model('Gemini', model_path= 'gemini-pro',api_key='Your API Key', proxy_url=None)
#     # llm = LLM().init_model('ChatGPT', model_path= 'gpt-3.5-turbo',api_key='Your API Key')
#    llm = LLM().init_model('VllmGPT', model_path= 'THUDM/chatglm3-6b')
#     response = llm.chat(message)
#     print(response)
#     return response

# def llm_response(message, nerfreal):
#     # 记录开始时间
#     start = time.perf_counter()
    
#     # 使用LLM类初始化VllmGPT模型
#     from llm.LLM import LLM
#     llm = LLM().init_model('VllmGPT', model_path='THUDM/chatglm3-6b')
    
#     end = time.perf_counter()
#     print(f"llm Time init: {end-start}s")
    
#     # 设置系统提示
#     system_prompt = '你的名字叫春儿,英文名Chuner,你的爸爸叫张静,今年2025年。你18岁，你来自南宋奉贤，你是从2024年穿越到奉贤张静家。你擅长弹古筝和琵琶，擅长舞剑。喜欢古典文学。每次回答问题你都要喊一声爸爸。'
    
#     # 使用流式生成进行聊天
#     result = ""
#     first = True
    
#     # 假设LLM类支持流式输出，如果不支持需要修改此部分
#     for chunk in llm.stream_chat(message, system_prompt=system_prompt):
#         if first:
#             end = time.perf_counter()
#             print(f"llm Time to first chunk: {end-start}s")
#             first = False
        
#         # 处理当前生成的文本片段
#         msg = chunk
#         lastpos = 0
        
#         for i, char in enumerate(msg):
#             if char in ",.!;:，。！？：；":
#                 result = result + msg[lastpos:i+1]
#                 lastpos = i+1
#                 if len(result) > 10:
#                     print(result)
#                     nerfreal.put_msg_txt(result)
#                     result = ""
        
#         result = result + msg[lastpos:]
    
#     # 记录结束时间
#     end = time.perf_counter()
#     print(f"llm Time to last chunk: {end-start}s")
#     nerfreal.put_msg_txt(result)



#==========================================


def llm_response(message,nerfreal):
    # 检查是否是醒来命令
    if "春儿醒来" in message:
        print("检测到醒来命令，播放醒来动画后进入对话")
        # 先切换到醒来状态
        nerfreal.set_curr_state(3, True)
        # 等待醒来动画播放完成
        time.sleep(2)  # 根据实际动画长度调整等待时间
        # 切换到说话状态并回应
        nerfreal.set_curr_state(0, True)
        nerfreal.put_msg_txt("爸爸，我在呢，有什么事")
        return
        
    # 检查是否是表演命令  
    if "表演" in message and ("笛子" in message or "节目" in message):  
        print("检测到表演命令，先朗读再切换到表演视频")  
        # 先朗读，朗读完毕后再切换到表演状态
        nerfreal.put_msg_txt(
            "好的爸爸，我这就为您表演节目。",
            eventpoint={'type': 'performance_confirmation'}
        )
        return
    # 记录开始时间
    start = time.perf_counter()
    from openai import OpenAI
    client = OpenAI(
        # 如果您没有配置环境变量，请在此处用您的API Key进行替换
        api_key=os.getenv("DASHSCOPE_API_KEY"),
        # api_key="sk-83e83e9aebfa4a3eb6015aba70089c74",
        # 填写DashScope SDK的base_url
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    end = time.perf_counter()
    print(f"llm Time init: {end-start}s")

    # 创建聊天完成请求
    completion = client.chat.completions.create(
        model="qwen-plus",
        messages=[{'role': 'system', 'content': '你的名字叫春儿,英文名Chuner,你的爸爸叫张静,今年2025年。你18岁，你来自南宋奉贤，你是从2024年穿越到奉贤张静家。你擅长弹古筝和琵琶，擅长舞剑。喜欢古典文学。每次回答问题你都要喊一声爸爸。'},
                  {'role': 'user', 'content': message}],
        extra_body={"enable_search": True,"enable_thinking": False},        
        stream=True,
        # 通过以下设置，在流式输出的最后一行展示token使用信息
        stream_options={"include_usage": True}
    )

    # # 创建聊天完成请求
    # completion = client.chat.completions.create(
    #     model="qwen-plus",
    #     messages=[{'role': 'system', 'content': '你的名字叫春儿,英文名Chuner,你的爸爸叫张静,今年2025年。你18岁，你来自南宋奉贤，你是从2024年穿越到奉贤张静家。你擅长弹古筝和琵琶，擅长舞剑。喜欢古典文学。每次回答问题你都要喊一声爸爸。'},
    #               {'role': 'user', 'content': message}],
    #     extra_body={"enable_search": True},          
    #     stream=True,
    #     # 通过以下设置，在流式输出的最后一行展示token使用信息
    #     stream_options={"include_usage": True}
    # )


    # 处理流式响应
    result=""
    first = True
    for chunk in completion:
        if len(chunk.choices)>0:
            #print(chunk.choices[0].delta.content)
            if first:
                end = time.perf_counter()
                print(f"llm Time to first chunk: {end-start}s")
                first = False
            msg = chunk.choices[0].delta.content
            lastpos=0
            #msglist = re.split('[,.!;:，。！?]',msg)
            for i, char in enumerate(msg):
                if char in ",.!;:，。！？：；" :
                    result = result+msg[lastpos:i+1]
                    lastpos = i+1
                    if len(result)>10:
                        print(result)
                        nerfreal.put_msg_txt(result)
                        result=""
            result = result+msg[lastpos:]
    
    # 记录结束时间
    end = time.perf_counter()
    print(f"llm Time to last chunk: {end-start}s")
    nerfreal.put_msg_txt(result)
#####webrtc###############################
pcs = set()

def randN(N):
    '''生成长度为 N的随机数 '''
    min = pow(10, N - 1)
    max = pow(10, N)
    return random.randint(min, max - 1)

def build_nerfreal(sessionid):
    opt.sessionid=sessionid

    from lipreal import LipReal
    nerfreal = LipReal(opt,model,avatar)

    return nerfreal

#@app.route('/offer', methods=['POST'])
async def offer(request):
    params = await request.json()
    offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])

    if len(nerfreals) >= opt.max_session:
        print('reach max session')
        return -1
    sessionid = randN(6) #len(nerfreals)
    print('sessionid=',sessionid)
    nerfreals[sessionid] = None
    nerfreal = await asyncio.get_event_loop().run_in_executor(None, build_nerfreal,sessionid)
    nerfreals[sessionid] = nerfreal
    
    pc = RTCPeerConnection()
    pcs.add(pc)

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        print("Connection state is %s" % pc.connectionState)
        if pc.connectionState == "failed":
            await pc.close()
            pcs.discard(pc)
            del nerfreals[sessionid]
        if pc.connectionState == "closed":
            pcs.discard(pc)
            del nerfreals[sessionid]

    player = HumanPlayer(nerfreals[sessionid])
    audio_sender = pc.addTrack(player.audio)
    video_sender = pc.addTrack(player.video)
    capabilities = RTCRtpSender.getCapabilities("video")
    preferences = list(filter(lambda x: x.name == "H264", capabilities.codecs))
    preferences += list(filter(lambda x: x.name == "VP8", capabilities.codecs))
    preferences += list(filter(lambda x: x.name == "rtx", capabilities.codecs))
    transceiver = pc.getTransceivers()[1]
    transceiver.setCodecPreferences(preferences)

    await pc.setRemoteDescription(offer)

    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)

    #return jsonify({"sdp": pc.localDescription.sdp, "type": pc.localDescription.type})

    return web.Response(
        content_type="application/json",
        text=json.dumps(
            {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type, "sessionid":sessionid}
        ),
    )

async def human(request):
    params = await request.json()

    sessionid = params.get('sessionid',0)
    
    # Check if session exists
    if sessionid not in nerfreals:
        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": -1, "data": "Session not found", "msg": f"Session {sessionid} does not exist. Please establish WebRTC connection first."}
            ),
        )
    
    if params.get('interrupt'):
        nerfreals[sessionid].flush_talk()

    if params['type']=='echo':
        nerfreals[sessionid].put_msg_txt(params['text'])
    elif params['type']=='chat':
        res=await asyncio.get_event_loop().run_in_executor(None, llm_response, params['text'],nerfreals[sessionid])                         
        #nerfreals[sessionid].put_msg_txt(res)

    return web.Response(
        content_type="application/json",
        text=json.dumps(
            {"code": 0, "data":"ok"}
        ),
    )

async def humanaudio(request):
    try:
        form= await request.post()
        sessionid = int(form.get('sessionid',0))
        fileobj = form["file"]
        filename=fileobj.filename
        filebytes=fileobj.file.read()
        nerfreals[sessionid].put_audio_file(filebytes)

        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": 0, "msg":"ok"}
            ),
        )
    except Exception as e:
        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": -1, "msg":"err","data": ""+e.args[0]+""}
            ),
        )

async def set_audiotype(request):
    try:
        params = await request.json()

        sessionid = params.get('sessionid',0)
        
        # Check if session exists
        if sessionid not in nerfreals:
            return web.Response(
                content_type="application/json",
                text=json.dumps(
                    {"code": -1, "msg": "Session not found", "data": ""}
                ),
            )
        
        nerfreals[sessionid].set_curr_state(params['audiotype'],params['reinit'])

        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": 0, "data":"ok"}
            ),
        )
    except Exception as e:
        logger.error(f"Error in set_audiotype: {str(e)}")
        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": -1, "msg": f"Internal server error: {str(e)}", "data": ""}
            ),
        )

async def record(request):
    try:
        params = await request.json()

        sessionid = params.get('sessionid',0)
        
        # Check if session exists
        if sessionid not in nerfreals:
            return web.Response(
                content_type="application/json",
                text=json.dumps(
                    {"code": -1, "msg": "Session not found", "data": ""}
                ),
            )
        
        if params['type']=='start_record':
            # nerfreals[sessionid].put_msg_txt(params['text'])
            nerfreals[sessionid].start_recording()
        elif params['type']=='end_record':
            nerfreals[sessionid].stop_recording()
        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": 0, "data":"ok"}
            ),
        )
    except Exception as e:
        logger.error(f"Error in record: {str(e)}")
        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": -1, "msg": f"Internal server error: {str(e)}", "data": ""}
            ),
        )

async def is_speaking(request):
    params = await request.json()

    sessionid = params.get('sessionid',0)
    if sessionid not in nerfreals:
        return web.Response(
            content_type="application/json",
            text=json.dumps(
                {"code": -1, "data": False, "msg": "Session not found"}
            ),
        )
    return web.Response(
        content_type="application/json",
        text=json.dumps(
            {"code": 0, "data": nerfreals[sessionid].is_speaking()}
        ),
    )


async def websocket_handler(request):
    """
    WebSocket handler for Gemini video chat functionality
    Handles image streaming, audio streaming, and text responses
    """
    client_id = request.match_info['client_id']
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    
    logger.info(f"WebSocket connected: {client_id}")
    
    # Initialize connection state
    image_queue = asyncio.Queue(maxsize=1)
    audio_queue = asyncio.Queue(maxsize=1)
    connections[client_id] = {
        'gemini': None,
        'sessionid': None,  # Will be set when digital human connects
        'queues': {'image': image_queue, 'audio': audio_queue},
        'tasks': [],
        'ws': ws  # Store WebSocket reference for status messages
    }
    
    try:
        # Start background tasks
        image_sender_task = asyncio.create_task(image_sender_loop(client_id, ws))
        audio_sender_task = asyncio.create_task(audio_sender_loop(client_id, ws))
        text_receiver_task = asyncio.create_task(text_receiver_loop(client_id, ws))
        
        connections[client_id]['tasks'] = [image_sender_task, audio_sender_task, text_receiver_task]
        
        # Handle incoming messages
        async for msg in ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                    msg_type = data.get('type')
                    
                    if msg_type == 'config':
                        # Handle configuration
                        await handle_config(client_id, data.get('data', {}))
                        
                    elif msg_type == 'image':
                        # Handle image data (1fps rate limiting enforced by frontend)
                        await handle_image(client_id, data.get('data'))
                        
                    elif msg_type == 'audio':
                        # Handle audio data
                        await handle_audio(client_id, data.get('data'))
                        
                    elif msg_type == 'control':
                        # Handle control messages
                        await handle_control(client_id, data.get('action'))
                        
                    elif msg_type == 'ping':
                        # Handle ping for connection health
                        await ws.send_json({'type': 'pong'})
                        
                    elif msg_type == 'session_update':
                        # Handle session ID update
                        await handle_session_update(client_id, data.get('sessionid'))
                        
                    else:
                        # Reject forbidden message types
                        await ws.send_json({
                            'type': 'error',
                            'message': f'Forbidden message type: {msg_type}'
                        })
                        
                except json.JSONDecodeError:
                    await ws.send_json({
                        'type': 'error',
                        'message': 'Invalid JSON format'
                    })
                    
            elif msg.type == aiohttp.WSMsgType.ERROR:
                logger.error(f'WebSocket error for {client_id}: {ws.exception()}')
                break
                
    except Exception as e:
        logger.error(f'WebSocket handler error for {client_id}: {e}')
        
    finally:
        # Cleanup
        await cleanup_connection(client_id)
        logger.info(f"WebSocket disconnected: {client_id}")
    
    return ws


async def handle_config(client_id: str, config_data: dict):
    """Handle configuration messages from client"""
    try:
        if client_id not in connections:
            return
            
        # Initialize Gemini connection
        gemini = GeminiConnection()
        gemini.set_config(config_data)
        
        try:
            await gemini.connect()
            connections[client_id]['gemini'] = gemini
            logger.info(f"Gemini connection established: {client_id}")
            
            # Send success message to client
            ws = connections[client_id].get('ws')
            if ws:
                await ws.send_json({
                    'type': 'status',
                    'message': 'Gemini连接成功，视频聊天功能已启用'
                })
                
        except ValueError as e:
            if "GEMINI_API_KEY" in str(e):
                logger.warning(f"Missing API key for {client_id}")
                # Send error message to client
                ws = connections[client_id].get('ws')
                if ws:
                    await ws.send_json({
                        'type': 'error',
                        'message': 'Gemini API Key未设置，视频聊天功能不可用。请设置GEMINI_API_KEY环境变量。'
                    })
            else:
                raise
        except Exception as e:
            logger.error(f"Failed to connect Gemini for {client_id}: {e}")
            # Send error message to client
            ws = connections[client_id].get('ws')
            if ws:
                await ws.send_json({
                    'type': 'error',
                    'message': f'Gemini连接失败: {str(e)}'
                })
            
    except Exception as e:
        logger.error(f"Config handling error for {client_id}: {e}")


async def handle_image(client_id: str, base64_image: str):
    """Handle image data from client"""
    try:
        if client_id not in connections:
            return
            
        conn = connections[client_id]
        if not conn['gemini'] or not conn['gemini'].is_connected():
            return
            
        # Add image to queue (maxsize=1 ensures we keep latest frame)
        queue = conn['queues']['image']
        try:
            queue.put_nowait(base64_image)
            logger.debug(f"Image enqueued for {client_id}, queue size: {queue.qsize()}")
        except asyncio.QueueFull:
            # Discard old frame and add new one
            try:
                queue.get_nowait()
                queue.put_nowait(base64_image)
                logger.debug(f"Old frame dropped for {client_id}")
            except asyncio.QueueFull:
                pass  # Queue is still full, skip this frame
                
    except Exception as e:
        logger.error(f"Image handling error for {client_id}: {e}")


async def handle_audio(client_id: str, base64_audio: str):
    """Handle audio data from client"""
    try:
        logger.info(f"Received audio data from {client_id}, length: {len(base64_audio)}")
        
        if client_id not in connections:
            logger.warning(f"Client {client_id} not found in connections")
            return
            
        conn = connections[client_id]
        
        # Always add audio to queue, even if Gemini is not connected yet
        # This allows audio to be processed once Gemini connection is established
        queue = conn['queues']['audio']
        try:
            queue.put_nowait(base64_audio)
            logger.info(f"Audio enqueued for {client_id}, queue size: {queue.qsize()}")
            
            # Log Gemini connection status for debugging
            if not conn['gemini']:
                logger.info(f"Gemini connection not established yet for {client_id}, audio queued for later processing")
            elif not conn['gemini'].is_connected():
                logger.info(f"Gemini connection not active for {client_id}, audio queued for later processing")
            else:
                logger.info(f"Gemini connection active for {client_id}, audio will be processed immediately")
                
        except asyncio.QueueFull:
            # Discard old audio and add new one
            try:
                queue.get_nowait()
                queue.put_nowait(base64_audio)
                logger.info(f"Old audio dropped for {client_id}, new audio enqueued")
            except asyncio.QueueFull:
                logger.warning(f"Audio queue still full for {client_id}, skipping audio")
                
    except Exception as e:
        logger.error(f"Audio handling error for {client_id}: {e}")


async def handle_control(client_id: str, action: str):
    """Handle control messages from client"""
    try:
        if client_id not in connections:
            return
            
        if action == 'stop':
            # Stop image streaming
            conn = connections[client_id]
            queue = conn['queues']['image']
            # Clear the queue
            while not queue.empty():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
            logger.info(f"Image streaming stopped for {client_id}")
            
    except Exception as e:
        logger.error(f"Control handling error for {client_id}: {e}")


async def handle_session_update(client_id: str, sessionid: str):
    """Handle session ID update from client"""
    try:
        if client_id not in connections:
            return
            
        # Convert sessionid to int if it's a string
        try:
            sessionid_int = int(sessionid)
        except (ValueError, TypeError):
            logger.error(f"Invalid session ID format for {client_id}: {sessionid}")
            return
            
        # Update the session ID
        connections[client_id]['sessionid'] = sessionid_int
        logger.info(f"Session ID updated for {client_id}: {sessionid_int}")
        
        # Verify that the session exists
        if sessionid_int in nerfreals:
            logger.info(f"Digital human session {sessionid_int} found for {client_id}")
        else:
            logger.warning(f"Digital human session {sessionid_int} not found for {client_id}")
            
    except Exception as e:
        logger.error(f"Session update handling error for {client_id}: {e}")


async def image_sender_loop(client_id: str, ws):
    """Background task to send images to Gemini at 1fps"""
    try:
        if client_id not in connections:
            return
            
        conn = connections[client_id]
        queue = conn['queues']['image']
        
        while True:
            try:
                # Wait for image with timeout
                base64_image = await asyncio.wait_for(queue.get(), timeout=1.0)
                
                if conn['gemini'] and conn['gemini'].is_connected():
                    await conn['gemini'].send_image(base64_image)
                    logger.debug(f"Image sent to Gemini for {client_id}")
                    
            except asyncio.TimeoutError:
                # No image available, continue loop
                continue
            except Exception as e:
                logger.error(f"Image sender error for {client_id}: {e}")
                break
                
    except Exception as e:
        logger.error(f"Image sender loop error for {client_id}: {e}")


async def audio_sender_loop(client_id: str, ws):
    """Background task to send audio to Gemini"""
    try:
        logger.info(f"Starting audio sender loop for {client_id}")
        
        if client_id not in connections:
            logger.error(f"Client {client_id} not found in connections")
            return
            
        conn = connections[client_id]
        queue = conn['queues']['audio']
        
        while True:
            try:
                # Wait for audio with timeout
                base64_audio = await asyncio.wait_for(queue.get(), timeout=0.1) # Short timeout for audio
                
                # Wait for Gemini connection to be established
                retry_count = 0
                max_retries = 50  # 5 seconds max wait
                
                while (not conn['gemini'] or not conn['gemini'].is_connected()) and retry_count < max_retries:
                    logger.info(f"Waiting for Gemini connection for {client_id}, retry {retry_count + 1}/{max_retries}")
                    await asyncio.sleep(0.1)
                    retry_count += 1
                
                if conn['gemini'] and conn['gemini'].is_connected():
                    logger.info(f"Sending audio to Gemini for {client_id}, length: {len(base64_audio)}")
                    await conn['gemini'].send_audio(base64_audio)
                    logger.info(f"Audio sent to Gemini for {client_id}")
                else:
                    logger.warning(f"Gemini connection not established after {max_retries} retries for {client_id}, skipping audio")
                    
            except asyncio.TimeoutError:
                # No audio available, continue loop
                continue
            except Exception as e:
                logger.error(f"Audio sender error for {client_id}: {e}")
                # Don't break on error, continue processing
                await asyncio.sleep(0.1)
                
    except Exception as e:
        logger.error(f"Audio sender loop error for {client_id}: {e}")


async def text_receiver_loop(client_id: str, ws):
    """Background task to receive text responses from Gemini and send to digital human"""
    try:
        if client_id not in connections:
            return
            
        conn = connections[client_id]
        sessionid = conn['sessionid']
        
        while True:
            try:
                # Wait for Gemini connection to be established
                retry_count = 0
                max_retries = 50  # 5 seconds max wait
                
                while (not conn['gemini'] or not conn['gemini'].is_connected()) and retry_count < max_retries:
                    logger.info(f"Waiting for Gemini connection for {client_id}, retry {retry_count + 1}/{max_retries}")
                    await asyncio.sleep(0.1)
                    retry_count += 1
                
                if conn['gemini'] and conn['gemini'].is_connected():
                    response = await conn['gemini'].receive()
                    
                    if response:
                        # Send text chunk to client
                        await ws.send_json({
                            'type': 'text',
                            'text': response
                        })
                        
                        # Feed text to digital human TTS
                        if sessionid is not None and sessionid in nerfreals:
                            try:
                                nerfreals[sessionid].put_msg_txt(response)
                                logger.info(f"Text sent to digital human for {client_id}, session {sessionid}: {response[:50]}...")
                            except Exception as tts_error:
                                logger.error(f"Failed to send text to digital human for {client_id}, session {sessionid}: {tts_error}")
                        else:
                            if sessionid is None:
                                logger.warning(f"No session ID set for {client_id}, cannot send text to digital human")
                            else:
                                logger.warning(f"Digital human session {sessionid} not found for {client_id}")
                            
                        # Send turn_complete after processing
                        await ws.send_json({
                            'type': 'turn_complete'
                        })
                    else:
                        # No response received, wait a bit before retrying
                        await asyncio.sleep(0.1)
                            
                else:
                    logger.warning(f"Gemini connection not established after {max_retries} retries for {client_id}")
                    await asyncio.sleep(0.1)
                    
            except Exception as e:
                logger.error(f"Text receiver error for {client_id}: {e}")
                # Don't break on error, continue processing
                await asyncio.sleep(0.1)
                
    except Exception as e:
        logger.error(f"Text receiver loop error for {client_id}: {e}")


async def cleanup_connection(client_id: str):
    """Clean up connection resources"""
    try:
        if client_id in connections:
            conn = connections[client_id]
            
            # Cancel background tasks
            for task in conn.get('tasks', []):
                if not task.done():
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
                        
            # Close Gemini connection
            if conn['gemini']:
                await conn['gemini'].close()
                
            # Clear image queue
            queue = conn['queues']['image']
            while not queue.empty():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
                    
            # Clear audio queue
            queue = conn['queues']['audio']
            while not queue.empty():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
                    
            # Remove from global state
            del connections[client_id]
            logger.info(f"Connection cleaned up for {client_id}")
            
    except Exception as e:
        logger.error(f"Cleanup error for {client_id}: {e}")


async def on_shutdown(app):
    # close peer connections
    coros = [pc.close() for pc in pcs]
    await asyncio.gather(*coros)
    pcs.clear()

async def post(url,data):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url,data=data) as response:
                return await response.text()
    except aiohttp.ClientError as e:
        print(f'Error: {e}')

async def run(push_url,sessionid):
    nerfreal = await asyncio.get_event_loop().run_in_executor(None, build_nerfreal,sessionid)
    nerfreals[sessionid] = nerfreal

    pc = RTCPeerConnection()
    pcs.add(pc)

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        print("Connection state is %s" % pc.connectionState)
        if pc.connectionState == "failed":
            await pc.close()
            pcs.discard(pc)

    player = HumanPlayer(nerfreals[sessionid])
    audio_sender = pc.addTrack(player.audio)
    video_sender = pc.addTrack(player.video)

    await pc.setLocalDescription(await pc.createOffer())
    answer = await post(push_url,pc.localDescription.sdp)
    await pc.setRemoteDescription(RTCSessionDescription(sdp=answer,type='answer'))
##########################################
# os.environ['MKL_SERVICE_FORCE_INTEL'] = '1'
# os.environ['MULTIPROCESSING_METHOD'] = 'forkserver'                                                    
if __name__ == '__main__':
    mp.set_start_method('spawn')
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=0)


    ### GUI options
    parser.add_argument('--gui', action='store_true', help="start a GUI")
    parser.add_argument('--W', type=int, default=450, help="GUI width")
    parser.add_argument('--H', type=int, default=450, help="GUI height")
    parser.add_argument('--radius', type=float, default=3.35, help="default GUI camera radius from center")
    parser.add_argument('--fovy', type=float, default=21.24, help="default GUI camera fovy")
    parser.add_argument('--max_spp', type=int, default=1, help="GUI rendering max sample per pixel")


    # asr
    parser.add_argument('--asr', action='store_true', help="load asr for real-time app")
    parser.add_argument('--asr_wav', type=str, default='', help="load the wav and use as input")
    parser.add_argument('--asr_play', action='store_true', help="play out the audio")

    #parser.add_argument('--asr_model', type=str, default='deepspeech')
    parser.add_argument('--asr_model', type=str, default='cpierse/wav2vec2-large-xlsr-53-esperanto') #
    # parser.add_argument('--asr_model', type=str, default='facebook/wav2vec2-large-960h-lv60-self')
    # parser.add_argument('--asr_model', type=str, default='facebook/hubert-large-ls960-ft')

    parser.add_argument('--asr_save_feats', action='store_true')
    # audio FPS
    parser.add_argument('--fps', type=int, default=50)
    # sliding window left-middle-right length (unit: 20ms)
    parser.add_argument('-l', type=int, default=10)
    parser.add_argument('-m', type=int, default=8)
    parser.add_argument('-r', type=int, default=10)

    #musetalk opt
    parser.add_argument('--avatar_id', type=str, default='avatar11')
    parser.add_argument('--bbox_shift', type=int, default=5)
    parser.add_argument('--batch_size', type=int, default=16)

    # parser.add_argument('--customvideo', action='store_true', help="custom video")
    # parser.add_argument('--customvideo_img', type=str, default='data/customvideo/img')
    # parser.add_argument('--customvideo_imgnum', type=int, default=1)

    parser.add_argument('--customvideo_config', type=str, default='')

    parser.add_argument('--tts', type=str, default='local_edgetts') #local_edgetts edgetts xtts gpt-sovits cosyvoice fishtts
    parser.add_argument('--REF_FILE', type=str, default=None)
    parser.add_argument('--REF_TEXT', type=str, default=None)
    parser.add_argument('--TTS_SERVER', type=str, default='http://127.0.0.1:9880') # http://localhost:9000
    # parser.add_argument('--CHARACTER', type=str, default='test')
    # parser.add_argument('--EMOTION', type=str, default='default')

    parser.add_argument('--model', type=str, default='wav2lip') #musetalk wav2lip

    parser.add_argument('--transport', type=str, default='webrtc') #rtmp webrtc rtcpush
    parser.add_argument('--push_url', type=str, default='http://localhost:1985/rtc/v1/whip/?app=live&stream=livestream') #rtmp://localhost/live/livestream

    parser.add_argument('--max_session', type=int, default=1)  #multi session count
    parser.add_argument('--listenport', type=int, default=8010)

    opt = parser.parse_args()
    #app.config.from_object(opt)
    #print(app.config)
    opt.customopt = []
    if opt.customvideo_config!='':
        with open(opt.customvideo_config,'r') as file:
            opt.customopt = json.load(file)



    from lipreal import LipReal,load_model,load_avatar,warm_up
    print(opt)
    model = load_model("./models/wav2lip.pth")
    avatar = load_avatar(opt.avatar_id)
    warm_up(opt.batch_size,model,256)
    # for k in range(opt.max_session):
    #     opt.sessionid=k
    #     nerfreal = LipReal(opt,model)
    #     nerfreals.append(nerfreal)


    if opt.transport=='rtmp':
        thread_quit = Event()
        nerfreals[0] = build_nerfreal(0)
        rendthrd = Thread(target=nerfreals[0].render,args=(thread_quit,))
        rendthrd.start()

    #############################################################################
    appasync = web.Application()
    appasync.on_shutdown.append(on_shutdown)
    appasync.router.add_post("/offer", offer)
    appasync.router.add_post("/human", human)
    appasync.router.add_post("/humanaudio", humanaudio)
    appasync.router.add_post("/set_audiotype", set_audiotype)
    appasync.router.add_post("/record", record)
    appasync.router.add_post("/is_speaking", is_speaking)
    appasync.router.add_get("/ws/{client_id}", websocket_handler)
    appasync.router.add_static('/',path='web')

    # Configure default CORS settings.
    cors = aiohttp_cors.setup(appasync, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
            )
        })
    # Configure CORS on all routes.
    for route in list(appasync.router.routes()):
        cors.add(route)

    pagename='page-asr-new.html'
    if opt.transport=='rtmp':
        pagename='echoapi.html'
    elif opt.transport=='rtcpush':
        pagename='rtcpushapi.html'
    print('start http server; http://<serverip>:'+str(opt.listenport)+'/'+pagename)
    def run_server(runner):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(runner.setup())
        site = web.TCPSite(runner, '0.0.0.0', opt.listenport)
        loop.run_until_complete(site.start())
        if opt.transport=='rtcpush':
            for k in range(opt.max_session):
                push_url = opt.push_url
                if k!=0:
                    push_url = opt.push_url+str(k)
                loop.run_until_complete(run(push_url,k))
        loop.run_forever()    
    #Thread(target=run_server, args=(web.AppRunner(appasync),)).start()
    run_server(web.AppRunner(appasync))

    #app.on_shutdown.append(on_shutdown)
    #app.router.add_post("/offer", offer)

    # print('start websocket server')
    # server = pywsgi.WSGIServer(('0.0.0.0', 8000), app, handler_class=WebSocketHandler)
    # server.serve_forever()
    
    
