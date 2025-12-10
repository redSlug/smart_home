import { useState, useEffect } from 'react'
import './App.css'
import Device from './Device'

function App() {
  const [devices, setDevices] = useState({})
  const [loading, setLoading] = useState(true)
  const [toggling, setToggling] = useState({})

  useEffect(() => {
    fetchDevices()
  }, [])

  const fetchDevices = async () => {
    try {
      const response = await fetch('/devices')
      const data = await response.json()
      setDevices(data)
      setLoading(false)
    } catch (error) {
      console.error('Error fetching devices:', error)
      setLoading(false)
    }
  }

  const toggleDevice = async (deviceName) => {
    setToggling(prev => ({ ...prev, [deviceName]: true }))
    try {
      const response = await fetch(`/toggle/${deviceName}`, { method: 'POST' })
      const result = await response.json()

      if (result.success) {
        setDevices(prev => ({
          ...prev,
          [deviceName]: {
            ...prev[deviceName],
            is_on: result.state === 'on'
          }
        }))
      } else {
        console.error(`Error toggling ${deviceName}:`, result.error)
      }
    } catch (error) {
      console.error('Error toggling device:', error)
    } finally {
      setToggling(prev => ({ ...prev, [deviceName]: false }))
    }
  }

  const refreshDevices = async () => {
    setLoading(true)
    try {
      const response = await fetch('/refresh', { method: 'POST' })
      const data = await response.json()
      setDevices(data.devices)
    } catch (error) {
      console.error('Error refreshing devices:', error)
    } finally {
      setLoading(false)
    }
  }

  const visibleDevicesList = Object.values(devices).filter(d => !d.has_children)
  const lightsOnCount = visibleDevicesList.filter(d => d.is_on).length
  const totalLights = visibleDevicesList.length
  const brightnessLevel = totalLights > 0 ? lightsOnCount / totalLights : 0

  useEffect(() => {
    document.documentElement.style.setProperty('--brightness', brightnessLevel)
  }, [brightnessLevel])

  if (loading) {
    return (
      <div className="app">
        <p>Loading devices...</p>
      </div>
    )
  }

  const visibleDevices = Object.entries(devices).filter(([name, device]) => !device.has_children)

  return (
      <div className="app">
        {visibleDevices.length === 0 ? (
            <p>No devices found. Make sure your devices are on the network.</p>
        ) : (
            <div className="devices-grid">
              {visibleDevices.map(([name, device]) => (
                  <Device
                      key={name}
                      name={name}
                      isOn={device.is_on}
                      isToggling={toggling[name]}
                      onToggle={toggleDevice}
                  />
              ))}
            </div>
        )}
      </div>
  )
}

export default App
