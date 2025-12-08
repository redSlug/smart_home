import './Device.css'

function Device({ name, isOn, isToggling, onToggle }) {
  return (
      <button
        onClick={() => onToggle(name)}
        disabled={isToggling}
        className={`toggle-btn ${isOn ? 'on' : 'off'}`}
      >
        {name.replace(/_/g, ' ')}
      </button>
  )
}

export default Device
