import { useEffect, useRef, useState } from "react";
import { WS_URL } from "../utils/constants";

export function useWebSocket(enabled, onMessage) {
  const [status, setStatus] = useState("disconnected");
  const onMessageRef = useRef(onMessage);

  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!enabled || !token) {
      setStatus("disconnected");
      return;
    }

    let stopped = false;
    let retryTimer;
    let socket;

    function connect() {
      setStatus("connecting");
      try {
        socket = new WebSocket(`${WS_URL}/notifications/`, [
          "mailflow.notifications",
          `jwt.${token}`,
        ]);
        socket.onopen = () => !stopped && setStatus("connected");
        socket.onmessage = ({ data }) => {
          if (stopped) return;
          let notification;
          try {
            notification = JSON.parse(data);
          } catch {
            return;
          }
          if (notification && typeof notification.success === "boolean") {
            onMessageRef.current(notification);
          }
        };
        socket.onerror = () => !stopped && setStatus("error");
        socket.onclose = () => {
          if (stopped) return;
          setStatus("disconnected");
          retryTimer = window.setTimeout(connect, 5000);
        };
      } catch {
        setStatus("error");
      }
    }

    connect();

    return () => {
      stopped = true;
      window.clearTimeout(retryTimer);
      if (socket) {
        socket.onopen = socket.onmessage = socket.onerror = socket.onclose = null;
        socket.close();
      }
    };
  }, [enabled]);

  return status;
}
