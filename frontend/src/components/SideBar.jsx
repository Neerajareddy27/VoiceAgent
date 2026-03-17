import { NavLink } from 'react-router-dom';

const NAV = [
  { to: '/', icon: '🏠', label: 'Dashboard' },
  { to: '/agents', icon: '🤖', label: 'Agents' },
  { to: '/knowledge', icon: '📚', label: 'Knowledge' },
  { to: '/calls', icon: '📞', label: 'Call Logs' },
];

export default function Sidebar({ company, onLogout }) {
  const BUSINESS_ICONS = { restaurant: '🍽️', clinic: '🏥', salon: '✂️', general: '🏢' };

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <span>🎙️</span> VoiceAgent
      </div>

      {NAV.map(item => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.to === '/'}
          className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
        >
          <span>{item.icon}</span> {item.label}
        </NavLink>
      ))}

      <div className="sidebar-bottom">
        <div className="company-badge">
          <strong>{BUSINESS_ICONS[company?.business_type] || '🏢'} {company?.name}</strong>
          <span>{company?.business_type}</span>
        </div>
        <button className="nav-item" style={{ width: '100%', background: 'none', border: 'none' }}
          onClick={onLogout}>
          <span>🚪</span> Switch Company
        </button>
      </div>
    </aside>
  );
}