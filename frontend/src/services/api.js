import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json',
  }
});

// Add API key to requests
api.interceptors.request.use(config => {
  const apiKey = localStorage.getItem('company_api_key');
  if (apiKey) {
    config.headers['X-API-Key'] = apiKey;
  }
  return config;
});

export const voiceAgentAPI = {
  sendAudio: async (audioBlob, sessionId, agentId) => {
    const formData = new FormData();
    formData.append('audio_file', audioBlob, 'recording.wav');
    formData.append('session_id', sessionId);
    formData.append('agent_id', agentId);
    
    const response = await api.post('/api/v1/voice-agent', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },
  
  uploadKnowledge: async (files, agentId) => {
    const formData = new FormData();
    files.forEach(file => formData.append('files', file));
    formData.append('agent_id', agentId);
    
    return api.post('/api/v1/knowledge/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  
  getCallLogs: async (agentId = null) => {
    const params = agentId ? { agent_id: agentId } : {};
    return api.get('/api/v1/calls', { params });
  }
};

export default api;