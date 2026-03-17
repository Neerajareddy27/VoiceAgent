import { useState, useEffect } from 'react';
import VoiceRecorder from './VoiceRecorder';
import { voiceAgentAPI } from '../services/api';

export default function AgentDashboard({ company }) {
  const [agents, setAgents] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [conversation, setConversation] = useState([]);
  const [audioUrl, setAudioUrl] = useState(null);

  const handleVoiceResult = (result) => {
    if (result.error) {
      setConversation(prev => [...prev, { role: 'error', content: result.error }]);
      return;
    }
    
    setConversation(prev => [
      ...prev,
      { role: 'assistant', content: result.text_response }
    ]);
    
    // Play response audio
    if (result.audio_url) {
      const audio = new Audio(result.audio_url);
      audio.play();
    }
  };

  return (
    <div className="dashboard">
      <header>
        <h1>{company?.name} Voice Agents</h1>
      </header>
      
      <div className="main-grid">
        {/* Agent Selector */}
        <aside className="agents-list">
          <h3>Active Agents</h3>
          {agents.map(agent => (
            <button 
              key={agent.id}
              onClick={() => setSelectedAgent(agent)}
              className={selectedAgent?.id === agent.id ? 'active' : ''}
            >
              {agent.name}
            </button>
          ))}
        </aside>
        
        {/* Voice Interface */}
        <section className="voice-interface">
          {selectedAgent ? (
            <>
              <div className="conversation">
                {conversation.map((msg, idx) => (
                  <div key={idx} className={`message ${msg.role}`}>
                    <strong>{msg.role === 'user' ? 'You' : 'Agent'}:</strong>
                    <p>{msg.content}</p>
                  </div>
                ))}
              </div>
              
              <VoiceRecorder 
                agentId={selectedAgent.id} 
                onResult={handleVoiceResult}
              />
            </>
          ) : (
            <p>Select an agent to start</p>
          )}
        </section>
        
        {/* Analytics */}
        <aside className="analytics">
          <h3>Today's Calls</h3>
          <CallLogs agentId={selectedAgent?.id} />
        </aside>
      </div>
    </div>
  );
}