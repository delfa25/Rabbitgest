import {
  BadgeEuro,
  HeartHandshake,
  LayoutDashboard,
  LogOut,
  Menu,
  Rabbit,
  Receipt,
  Scale,
  SlidersHorizontal,
  UserCircle2,
  X,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { ImportExcelModal } from "./components/ImportExcelModal";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { DashboardPage } from "./pages/DashboardPage";
import { DepensesPage } from "./pages/DepensesPage";
import { EngraissementPage } from "./pages/EngraissementPage";
import { LapinsPage } from "./pages/LapinsPage";
import { LoginPage } from "./pages/LoginPage";
import { ParametresPage } from "./pages/ParametresPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ReproductionPage } from "./pages/ReproductionPage";
import { VentesPage } from "./pages/VentesPage";

type ProtectedTab =
  | "dashboard"
  | "lapins"
  | "reproduction"
  | "engraissement"
  | "ventes"
  | "depenses"
  | "parametres";

interface NavDef {
  id: ProtectedTab;
  label: string;
  title: string;
  icon: ReactNode;
}

function VerticalNavItem({
  active,
  icon,
  label,
  onClick,
}: {
  active: boolean;
  icon: ReactNode;
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-left text-sm transition ${
        active
          ? "border-l-4 border-beige-fauve bg-fauve font-bold text-blanc shadow-md"
          : "font-medium text-blanc/85 hover:bg-fauve-light hover:text-blanc"
      }`}
    >
      <span className="shrink-0">{icon}</span>
      <span className="truncate">{label}</span>
    </button>
  );
}

function AppContent() {
  const { user, loading, logout, canAccess } = useAuth();
  const [authView, setAuthView] = useState<"login" | "register">("login");
  const [tab, setTab] = useState<ProtectedTab>("dashboard");
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    if (user && !canAccess("lapins", "lecture") && tab === "lapins") setTab("dashboard");
    if (user && !canAccess("reproduction", "lecture") && tab === "reproduction") setTab("dashboard");
    if (user && !canAccess("engraissement", "lecture") && tab === "engraissement") {
      setTab("dashboard");
    }
    if (user && !canAccess("ventes", "lecture") && tab === "ventes") setTab("dashboard");
    if (user && !canAccess("depenses", "lecture") && tab === "depenses") setTab("dashboard");
  }, [user, tab, canAccess]);

  // Raccourci caché réservé à l'administrateur : Ctrl + Alt + Shift + I
  useEffect(() => {
    if (user?.role !== "admin") {
      setImportModalOpen(false);
      return;
    }
    function onKeyDown(e: KeyboardEvent) {
      if (e.ctrlKey && e.altKey && e.shiftKey && e.key.toLowerCase() === "i") {
        e.preventDefault();
        setImportModalOpen((prev) => !prev);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [user]);

  if (loading) {
    return (
      <div className="grid min-h-screen place-items-center bg-fond p-6">
        <div className="ui-card w-full max-w-sm text-center text-sm text-encre-soft">
          Vérification de la session…
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="grid min-h-screen place-items-center bg-fond p-4 sm:p-6">
        <div className="w-full max-w-md rounded-2xl border border-beige-fauve/70 border-t-4 border-t-fauve-dark bg-white p-7 shadow-modal">
          <div className="mb-6 flex items-center gap-3">
            <div className="grid h-11 w-11 place-items-center rounded-xl bg-fauve-dark text-blanc shadow-sm">
              <Rabbit className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-fauve-dark">Cuniculture</h1>
              <p className="text-xs text-encre-soft">Gestion &amp; suivi d&apos;élevage cunicole</p>
            </div>
          </div>
          {authView === "login" ? (
            <LoginPage onSwitchToRegister={() => setAuthView("register")} />
          ) : (
            <RegisterPage onSwitchToLogin={() => setAuthView("login")} />
          )}
        </div>
      </div>
    );
  }

  const navItems: NavDef[] = [
    {
      id: "dashboard",
      label: "Tableau de bord",
      title: "Tableau de bord",
      icon: <LayoutDashboard className="h-4 w-4" />,
    },
    ...(canAccess("lapins", "lecture")
      ? [
          {
            id: "lapins" as const,
            label: "Lapins",
            title: "Lapins & Généalogie",
            icon: <Rabbit className="h-4 w-4" />,
          },
        ]
      : []),
    ...(canAccess("reproduction", "lecture")
      ? [
          {
            id: "reproduction" as const,
            label: "Reproduction",
            title: "Reproduction",
            icon: <HeartHandshake className="h-4 w-4" />,
          },
        ]
      : []),
    ...(canAccess("engraissement", "lecture")
      ? [
          {
            id: "engraissement" as const,
            label: "Engraissement",
            title: "Engraissement & Rationnement",
            icon: <Scale className="h-4 w-4" />,
          },
        ]
      : []),
    ...(canAccess("ventes", "lecture")
      ? [
          {
            id: "ventes" as const,
            label: "Ventes",
            title: "Ventes",
            icon: <BadgeEuro className="h-4 w-4" />,
          },
        ]
      : []),
    ...(canAccess("depenses", "lecture")
      ? [
          {
            id: "depenses" as const,
            label: "Dépenses",
            title: "Dépenses",
            icon: <Receipt className="h-4 w-4" />,
          },
        ]
      : []),
    {
      id: "parametres",
      label: "Paramètres",
      title: "Paramètres, Employés & Sécurité",
      icon: <SlidersHorizontal className="h-4 w-4" />,
    },
  ];

  const currentNav = navItems.find((item) => item.id === tab) ?? navItems[0];

  function selectTab(next: ProtectedTab) {
    setTab(next);
    setMobileMenuOpen(false);
  }

  return (
    <div className="flex min-h-screen w-full overflow-x-hidden bg-fond">
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-30 bg-encre/40 backdrop-blur-xs lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Navigation verticale (identique sur toutes les pages) */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex h-screen w-64 shrink-0 flex-col bg-gradient-to-b from-fauve-deep to-fauve-dark px-3.5 text-blanc shadow-xl transition-transform duration-200 lg:sticky lg:top-0 lg:translate-x-0 ${
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 shrink-0 items-center justify-between gap-2 border-b-2 border-beige-fauve/30 px-1">
          <div className="flex min-w-0 items-center gap-3">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-beige-fauve/40 bg-white/15">
              <Rabbit className="h-5 w-5 text-blanc" />
            </div>
            <div className="min-w-0">
              <div className="truncate text-base font-bold text-blanc">{user.elevage_nom}</div>
              <div className="text-xs text-beige-fauve">Gestion cunicole</div>
            </div>
          </div>
          <button
            type="button"
            className="rounded-lg p-1 text-blanc/80 hover:bg-white/10 lg:hidden"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Fermer le menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto py-4">
          {navItems.map((item) => (
            <VerticalNavItem
              key={item.id}
              active={tab === item.id}
              icon={item.icon}
              label={item.label}
              onClick={() => selectTab(item.id)}
            />
          ))}
        </nav>

        <div className="shrink-0 border-t border-beige-fauve/30 py-4">
          <button
            type="button"
            onClick={logout}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-beige-fauve/45 bg-white/10 px-3.5 py-2.5 text-sm font-semibold text-blanc transition hover:border-beige-fauve hover:bg-fauve"
          >
            <LogOut className="h-4 w-4" />
            <span>Déconnexion</span>
          </button>
        </div>
      </aside>

      {/* Colonne principale + Barre horizontale uniforme sur toutes les pages */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 shrink-0 border-b-2 border-beige-fauve bg-white/95 backdrop-blur-sm">
          <div className="flex h-16 items-center justify-between gap-4 px-4 sm:px-7">
            <div className="flex min-w-0 items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                className="shrink-0 rounded-xl border border-beige-soft p-2 text-fauve-dark hover:bg-beige-cream lg:hidden"
                aria-label="Ouvrir le menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <h2 className="truncate text-lg font-bold text-fauve-dark sm:text-xl">
                {currentNav.title}
              </h2>
            </div>

            <div className="flex shrink-0 items-center gap-2.5">
              <div className="flex items-center gap-2 rounded-full border border-beige-fauve/70 bg-fond px-3 py-1 text-xs sm:text-sm">
                <UserCircle2 className="h-4 w-4 shrink-0 text-fauve-dark" />
                <span className="max-w-[140px] truncate font-medium text-encre sm:max-w-[240px]">
                  {user.email}
                </span>
                <span className="rounded-full bg-fauve px-2 py-0.5 text-[11px] font-bold uppercase text-blanc">
                  {user.role}
                </span>
              </div>
            </div>
          </div>

          {/* Barre horizontale synchronisée sur petits/moyens écrans */}
          <nav
            aria-label="Navigation horizontale"
            className="flex items-center gap-1.5 overflow-x-auto border-t border-beige-soft/70 bg-fond/70 px-4 py-2 sm:px-7 lg:hidden"
          >
            {navItems.map((item) => {
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => selectTab(item.id)}
                  className={`inline-flex shrink-0 items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                    active
                      ? "bg-fauve text-blanc shadow-sm"
                      : "bg-white text-encre-soft hover:bg-beige-cream hover:text-fauve-dark"
                  }`}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-4 sm:p-7">
          {tab === "lapins" && canAccess("lapins", "lecture") ? (
            <LapinsPage />
          ) : tab === "reproduction" && canAccess("reproduction", "lecture") ? (
            <ReproductionPage />
          ) : tab === "engraissement" && canAccess("engraissement", "lecture") ? (
            <EngraissementPage />
          ) : tab === "ventes" && canAccess("ventes", "lecture") ? (
            <VentesPage />
          ) : tab === "depenses" && canAccess("depenses", "lecture") ? (
            <DepensesPage />
          ) : tab === "parametres" ? (
            <ParametresPage />
          ) : (
            <DashboardPage />
          )}
        </main>
      </div>

      {user.role === "admin" && (
        <ImportExcelModal open={importModalOpen} onClose={() => setImportModalOpen(false)} />
      )}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
