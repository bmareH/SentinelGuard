import React from 'react';
import { Box, Typography, Button } from '@mui/material';
import LiveAlerts from '../components/LiveAlerts';
import { createTestAlert } from '../services/api'; // Ensure this is imported[cite: 8]

const AlertsPage = () => {
  const handleCreateTestAlert = async () => {
    try {
      console.log("Sending test alert request to backend...");
      await createTestAlert(); 
      // Note: You won't see a change here yet; the alert comes back through the WebSocket
    } catch (error) {
      console.error("Failed to trigger test alert:", error);
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
        <Typography variant="h4">Live Alerts</Typography>
        <Button variant="contained" onClick={handleCreateTestAlert}>
          Create Test Alert
        </Button>
      </Box>
      <LiveAlerts />
    </Box>
  );
};

export default AlertsPage;