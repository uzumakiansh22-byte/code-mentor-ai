import { AmbientBackground } from "./components/background/AmbientBackground";
import { AuthModal } from "./components/auth/AuthModal";
import { AuthProvider } from "./hooks/useAuth";
import { ChatPage } from "./pages/ChatPage";
import { HomePage } from "./pages/HomePage";
import { Navbar } from "./layouts/Navbar";

export default function App() {
  return (
    <AuthProvider>
      <AmbientBackground />
      <Navbar />
      <main className="relative mx-auto w-[min(1180px,calc(100%-1.5rem))] pb-20">
        <HomePage />
        <ChatPage />
      </main>
      <AuthModal />
    </AuthProvider>
  );
}
