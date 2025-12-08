import './Device.css'

function Device({ name, isToggling, onToggle }) {
  return (
      <button
        onClick={() => onToggle(name)}
        disabled={isToggling}
        className="toggle-btn"
      >
        {name.replace(/_/g, ' ')}
      </button>
  )
}

export default Device
