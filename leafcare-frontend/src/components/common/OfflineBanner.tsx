import { WifiOff } from "lucide-react";
import { useOnlineStatus } from "../../hooks/useOnlineStatus";

export default function OfflineBanner() {
  const online = useOnlineStatus();
  return online ? null : <div className="offline-banner" role="status"><WifiOff size={15} /> You’re offline. Connect to analyze a leaf or load source-based advice.</div>;
}