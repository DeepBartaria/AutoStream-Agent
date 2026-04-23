import { useState, useRef, useEffect } from 'react'
import { Send, Bot, User } from 'lucide-react'
import './index.css'

function App() {
  const [messages, setMessages] = useState([
    { role: 'agent', content: 'Hi there! I am the AutoStream Assistant. How can I help you today?' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [intent, setIntent] = useState('casual'); // NEW STATE
  const bottomRef = useRef(null);

  // We generate a deterministic thread_id for this mock session
  // In a real app, this would be tied to user auth or cookie.
  const threadId = useRef(`sess_${Math.random().toString(36).substring(7)}`);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:8000/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          thread_id: threadId.current, 
          message: userMessage 
        }),
      });

      if (!response.ok) throw new Error('Network response was not ok');
      const data = await response.json();

      setMessages(prev => [...prev, { role: 'agent', content: data.reply }]);
      if (data.intent) setIntent(data.intent); // UPDATE INTENT
    } catch (error) {
      console.error('Error fetching chat:', error);
      setMessages(prev => [...prev, { role: 'agent', content: 'Sorry, our systems are offline. Please try again later.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="app-container">
      <header className="header">
        <div className="header-icon">
          <Bot color="white" size={24} />
        </div>
        <div>
          <h1 className="header-title">AutoStream</h1>
          <p className="header-subtitle">Intelligent Video Editing Assistant</p>
        </div>
        
        {/* INTENT BADGE DISPLAY */}
        <div className={`intent-badge intent-${intent}`}>
          {intent.replace('_', ' ')}
        </div>
      </header>

      <main className="chat-container">
        {messages.map((msg, idx) => (
          <div key={idx} className={`message ${msg.role}`}>
            {msg.content}
          </div>
        ))}
        {isLoading && (
          <div className="typing-indicator">
            <div className="dot"></div>
            <div className="dot"></div>
            <div className="dot"></div>
          </div>
        )}
        <div ref={bottomRef} />
      </main>

      <form className="input-container" onSubmit={handleSend}>
        <input
          type="text"
          className="chat-input"
          placeholder="Ask about our pricing or plans..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={isLoading}
        />
        <button type="submit" className="send-button" disabled={!input.trim() || isLoading}>
          <Send size={18} />
        </button>
      </form>
    </div>
  )
}

export default App
