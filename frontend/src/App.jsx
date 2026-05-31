import { useState, useRef, useEffect } from 'react'
import axios from 'axios'

const BACKEND_URL = 'http://localhost:8013'

function App() {
  const [isRecording, setIsRecording] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [statusMessage, setStatusMessage] = useState('点击麦克风开始录音')
  const [audioUrl, setAudioUrl] = useState(null)
  const [result, setResult] = useState(null)
  
  const mediaRecorderRef = useRef(null)
  const audioChunksRef = useRef([])
  const audioRef = useRef(null)

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm'
      })
      
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        await uploadAudio(audioBlob)
        
        stream.getTracks().forEach(track => track.stop())
      }

      mediaRecorder.start()
      setIsRecording(true)
      setStatusMessage('正在录音中... 点击停止按钮完成录音')
    } catch (error) {
      console.error('录音失败:', error)
      setStatusMessage('无法访问麦克风，请检查权限设置')
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop()
      setIsRecording(false)
      setStatusMessage('正在处理中...')
    }
  }

  const uploadAudio = async (audioBlob) => {
    setIsProcessing(true)
    
    try {
      const formData = new FormData()
      formData.append('audio', audioBlob, 'recording.webm')

      setStatusMessage('正在上传音频...')
      
      const response = await axios.post(`${BACKEND_URL}/api/process-audio`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        responseType: 'blob',
        timeout: 60000
      })

      // 从响应头中提取结果信息（axios 会将响应头键名转为小写）
      const headers = response.headers
      console.log('Response headers:', headers) // 调试日志

      const parseMeetingPoints = () => {
        const encoded = headers['x-meeting-points']
        if (!encoded) return []

        try {
          const decoded = decodeURIComponent(encoded)
          const points = JSON.parse(decoded)
          return Array.isArray(points) ? points : []
        } catch (error) {
          console.warn('解析推荐地点列表失败:', error)
          return []
        }
      }
      
      const resultData = {
        requestId: headers['x-request-id'] || '',
        asrText: headers['x-asr-text'] ? decodeURIComponent(headers['x-asr-text']) : '未识别到内容',
        myLocation: headers['x-my-location'] ? decodeURIComponent(headers['x-my-location']) : '未提取到位置',
        friendLocation: headers['x-friend-location'] ? decodeURIComponent(headers['x-friend-location']) : '未提取到位置',
        meetingPoint: headers['x-meeting-point'] ? decodeURIComponent(headers['x-meeting-point']) : '未计算出相遇点',
        meetingPoints: parseMeetingPoints(),
        answerText: headers['x-answer-text'] ? decodeURIComponent(headers['x-answer-text']) : '未生成回答',
        resultFile: headers['x-result-file'] || ''
      }
      
      console.log('Extracted result data:', resultData) // 调试日志
      
      setResult(resultData)
      setStatusMessage('处理完成，正在播放语音回答...')
      
      const audioUrl = URL.createObjectURL(response.data)
      setAudioUrl(audioUrl)
      
      if (audioRef.current) {
        audioRef.current.src = audioUrl
        audioRef.current.play()
      }
      
    } catch (error) {
      console.error('处理失败:', error)
      if (error.code === 'ECONNABORTED') {
        setStatusMessage('请求超时，请重试')
      } else if (error.response) {
        setStatusMessage(`处理失败: ${error.response.status} ${error.response.statusText}`)
      } else if (error.request) {
        setStatusMessage('无法连接到后端服务，请确保后端服务已启动')
      } else {
        setStatusMessage(`错误: ${error.message}`)
      }
    } finally {
      setIsProcessing(false)
    }
  }

  const handleAudioEnded = () => {
    setStatusMessage('播放完成，点击麦克风重新开始')
  }

  const openNavigation = (point) => {
    const keyword = [point.name, point.address].filter(Boolean).join(' ')
    const url = `https://ditu.amap.com/search?query=${encodeURIComponent(keyword)}`
    window.open(url, '_blank', 'noopener,noreferrer')
  }

  useEffect(() => {
    return () => {
      if (audioUrl) {
        URL.revokeObjectURL(audioUrl)
      }
    }
  }, [audioUrl])

  return (
    <div className="app">
      <div className="container">
        <h1>🗺️ 相遇点推荐助手</h1>
        <p className="subtitle">说出你和朋友的位置，我来帮你找相遇点</p>

        <div className="recording-area">
          <button
            className={`mic-button ${isRecording ? 'recording' : ''}`}
            onClick={isRecording ? stopRecording : startRecording}
            disabled={isProcessing}
          >
            {isRecording ? (
              <svg className="mic-icon pulse" viewBox="0 0 24 24" fill="currentColor">
                <rect x="9" y="7" width="6" height="10" rx="3" />
              </svg>
            ) : (
              <svg className="mic-icon" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/>
                <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
              </svg>
            )}
          </button>

          <div className="status-message">
            <span className={isProcessing ? 'processing' : ''}>
              {statusMessage}
            </span>
          </div>
        </div>

        {result && (
          <div className="result-panel">
            <h3>📊 处理结果</h3>
            
            <div className="result-section">
              <div className="result-label">📍 位置信息</div>
              <div className="location-grid">
                <div className="location-item">
                  <span className="location-icon">👤</span>
                  <span className="location-text">我的位置：{result.myLocation}</span>
                </div>
                <div className="location-item">
                  <span className="location-icon">👥</span>
                  <span className="location-text">朋友位置：{result.friendLocation}</span>
                </div>
              </div>
            </div>

            <div className="result-section highlight">
              <div className="result-label">🎯 推荐相遇点</div>
              {result.meetingPoints?.length > 0 ? (
                <div className="meeting-point-list">
                  {result.meetingPoints.map((point, index) => (
                    <div className="meeting-point-card" key={`${point.poi_id || point.name}-${index}`}>
                      <div className="meeting-point-name">
                        <span className="meeting-point-index">{index + 1}</span>
                        <span>{point.name}</span>
                        {point.type && <span className="meeting-point-type">{point.type}</span>}
                      </div>
                      <div className="meeting-point-meta">
                        <span className="meeting-point-address">
                          📍 {point.address || '暂无详细地址'}
                        </span>
                        <button
                          className="nav-button"
                          type="button"
                          onClick={() => openNavigation(point)}
                        >
                          导航
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="result-value meeting-point">{result.meetingPoint}</div>
              )}
            </div>

            <div className="result-footer">
              <small>请求ID: {result.requestId}</small>
            </div>
          </div>
        )}

        <div className="instructions">
          <h3>使用说明</h3>
          <ol>
            <li>点击麦克风按钮开始录音</li>
            <li>说出你和朋友的位置，例如："我在天安门，朋友在故宫"</li>
            <li>点击停止按钮，系统将自动处理并推荐相遇点</li>
            <li>听取语音播报的推荐结果</li>
          </ol>
        </div>

        <audio
          ref={audioRef}
          onEnded={handleAudioEnded}
          style={{ display: 'none' }}
        />
      </div>
    </div>
  )
}

export default App
