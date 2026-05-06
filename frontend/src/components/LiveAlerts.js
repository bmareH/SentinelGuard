import React, { useState, useEffect, useRef } from 'react';
import { List, ListItem, ListItemText, Paper, Chip, Box } from '@mui/material';
import { WS_URL } from '../services/api';

const LiveAlerts = () => {
  const [alerts, setAlerts] = useState([]);
  const socketRef = useRef(null);

  useEffect(() => {
    if (socketRef.current) return;

    const connectWebSocket = () => {
      const socket = new WebSocket(WS_URL);
      socketRef.current = socket;

      socket.onopen = () => console.log("Connected to SentinelGuard WebSocket");
      socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'alert') {
            setAlerts(prev => [data.payload, ...prev]);
          }
        } catch (err) { console.error("WS Parse Error:", err); }
      };
      socket.onclose = () => {
        socketRef.current = null;
        setTimeout(connectWebSocket, 3000);
      };
    };

    connectWebSocket();
    return () => { if (socketRef.current) socketRef.current.close(); };
  }, []);

  const getSeverityChip = (severity) => {
  let color = 'default';
  if (severity === 'CRITICAL') color = 'error';
  if (severity === 'HIGH') color = 'warning';
  if (severity === 'MEDIUM') color = 'info'; // Add color for medium alerts
  return <Chip label={severity} color={color} size="small" sx={{ mr: 1 }} />;
};

  return (
    <Paper sx={{ backgroundColor: '#1e1e1e', mt: 2 }}>
      <List>
        {alerts.length === 0 ? (
          <ListItem><ListItemText secondary="Waiting for system activity..." /></ListItem>
        ) : (
          alerts.map((alert, idx) => (
            <ListItem key={idx} divider>
              <ListItemText
                primary={<Box sx={{ display: 'flex' }}>{getSeverityChip(alert.severity)}{alert.message}</Box>}
                // If alert.source is missing, it will default to "Heuristic Engine"
                secondary={`Source: ${alert.source || 'Heuristic Engine'} | ${new Date().toLocaleTimeString()}`}
              />
            </ListItem>
          ))
        )}
      </List>
    </Paper>
  );
};

export default LiveAlerts;