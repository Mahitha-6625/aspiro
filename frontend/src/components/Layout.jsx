import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Route,
  BookOpen,
  ClipboardCheck,
  Timer,
  Terminal,
  Bot,
  TrendingUp,
  UserCircle,
  Users,
  FolderKanban,
  BarChart3,
  FileText,
  HelpCircle,
  LogOut,
  GraduationCap,
  ChevronDown,
  Menu,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

const NAV_BY_ROLE = {
  student: [
    { to: "/student/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/student/study-path", label: "AI Study Path", icon: Route },
    { to: "/student/courses", label: "Courses", icon: BookOpen, isCoursesDropdown: true },
    { to: "/student/assessments", label: "Assessments", icon: ClipboardCheck },
    { to: "/student/examinations", label: "Online Exams", icon: Timer },
    { to: "/student/playground", label: "Code Playground", icon: Terminal },
    { to: "/student/assistant", label: "AI Assistant (RAG)", icon: Bot },
    { to: "/student/progress", label: "Progress Tracking", icon: TrendingUp },
    { to: "/student/profile", label: "Student Profile", icon: UserCircle },
  ],
  teacher: [
    { to: "/teacher/dashboard", label: "Teacher Dashboard", icon: LayoutDashboard },
    { to: "/teacher/courses", label: "Course & Topics", icon: BookOpen },
    { to: "/teacher/resources", label: "Resource Manager", icon: FileText },
    { to: "/teacher/questions", label: "Question Bank", icon: HelpCircle },
    { to: "/teacher/evaluations", label: "Assessments & Exams", icon: ClipboardCheck },
    { to: "/teacher/students", label: "Student Performance", icon: GraduationCap },
  ],
  admin: [
    { to: "/admin/dashboard", label: "Admin Dashboard", icon: LayoutDashboard },
    { to: "/admin/users", label: "User Management", icon: Users },
    { to: "/admin/content", label: "Content Management", icon: FolderKanban },
    { to: "/admin/analytics", label: "Analytics & Monitoring", icon: BarChart3 },
  ],
};

function getInitials(name) {
  const parts = String(name || "U").trim().split(/\s+/).filter(Boolean);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

export default function Layout({ title, children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const mainAreaRef = useRef(null);
  const navbarRef = useRef(null);
  const navCenterRef = useRef(null);
  const measureItemRefs = useRef([]);
  const moreMeasureRef = useRef(null);
  const coursesBtnRef = useRef(null);
  const coursesMenuRef = useRef(null);
  const moreBtnRef = useRef(null);
  const moreMenuRef = useRef(null);
  const userBtnRef = useRef(null);
  const userMenuRef = useRef(null);
  const mobileBtnRef = useRef(null);
  const mobileMenuRef = useRef(null);

  const navItems = NAV_BY_ROLE[user?.role] || [];
  const [visibleCount, setVisibleCount] = useState(navItems.length);
  const [openMenu, setOpenMenu] = useState(null); // "courses" | "more" | "user" | "mobile" | null
  const [mobileCoursesOpen, setMobileCoursesOpen] = useState(false);

  const [coursesList, setCoursesList] = useState([]);
  const [coursesLoading, setCoursesLoading] = useState(false);
  const [coursesError, setCoursesError] = useState("");
  const coursesFetchedRef = useRef(false);

  const fetchStudentCourses = useCallback(async () => {
    if (user?.role !== "student") return;
    setCoursesLoading(true);
    setCoursesError("");
    try {
      const res = await api.get("/student/courses");
      setCoursesList(res.data.data.courses || []);
      coursesFetchedRef.current = true;
    } catch (err) {
      setCoursesError(err.response?.data?.message || "Failed to load courses.");
    } finally {
      setCoursesLoading(false);
    }
  }, [user?.role]);

  // Load published courses when logged in as a student, and refresh progress on course routes
  useEffect(() => {
    if (user?.role === "student") {
      fetchStudentCourses();
    } else {
      setCoursesList([]);
      coursesFetchedRef.current = false;
    }
  }, [user?.role, location.pathname, fetchStudentCourses]);

  // Reset scroll to top and close all open menus on route change
  useEffect(() => {
    if (mainAreaRef.current) {
      mainAreaRef.current.scrollTop = 0;
    }
    setOpenMenu(null);
    setMobileCoursesOpen(false);
  }, [location.pathname, location.search]);

  // Measure horizontal nav items so links never wrap or overflow
  const recomputeVisibleCount = () => {
    const container = navCenterRef.current;
    if (!container || container.clientWidth === 0) {
      setVisibleCount(navItems.length);
      return;
    }

    const available = Math.max(0, container.clientWidth - 8);
    const widths = navItems.map((_, idx) => {
      const el = measureItemRefs.current[idx];
      return el ? Math.ceil(el.getBoundingClientRect().width || el.offsetWidth) : 0;
    });
    const gap = 4;

    const totalAll = widths.reduce((sum, w, idx) => sum + w + (idx > 0 ? gap : 0), 0);
    if (totalAll <= available) {
      setVisibleCount(navItems.length);
      return;
    }

    const moreWidth = Math.ceil(moreMeasureRef.current?.getBoundingClientRect().width || 88) + gap;
    let used = 0;
    let count = 0;
    for (let i = 0; i < widths.length; i += 1) {
      const nextWidth = widths[i] + (i > 0 ? gap : 0);
      if (used + nextWidth + moreWidth <= available) {
        used += nextWidth;
        count += 1;
      } else {
        break;
      }
    }
    setVisibleCount(Math.max(1, count));
  };

  useLayoutEffect(() => {
    recomputeVisibleCount();
    if (!navCenterRef.current || typeof ResizeObserver === "undefined") {
      window.addEventListener("resize", recomputeVisibleCount);
      return () => window.removeEventListener("resize", recomputeVisibleCount);
    }
    const observer = new ResizeObserver(() => recomputeVisibleCount());
    observer.observe(navCenterRef.current);
    return () => observer.disconnect();
  }, [user?.role, navItems.length]);

  // Close menus on outside click & Escape key
  useEffect(() => {
    if (!openMenu) return undefined;

    const onPointerDown = (e) => {
      if (navbarRef.current && !navbarRef.current.contains(e.target)) {
        setOpenMenu(null);
      }
    };

    const onKeyDown = (e) => {
      if (e.key === "Escape") {
        const triggerMap = {
          courses: coursesBtnRef.current,
          more: moreBtnRef.current,
          user: userBtnRef.current,
          mobile: mobileBtnRef.current,
        };
        const returnFocus = triggerMap[openMenu];
        setOpenMenu(null);
        if (returnFocus) returnFocus.focus();
      }
    };

    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [openMenu]);

  // Refresh courses when Courses dropdown or mobile submenu opens if there was a prior error or no fetch yet
  const toggleCoursesMenu = () => {
    setOpenMenu((prev) => {
      const next = prev === "courses" ? null : "courses";
      if (next === "courses" && (!coursesFetchedRef.current || coursesError)) {
        fetchStudentCourses();
      }
      return next;
    });
  };

  const toggleMobileCourses = () => {
    setMobileCoursesOpen((prev) => {
      const next = !prev;
      if (next && (!coursesFetchedRef.current || coursesError)) {
        fetchStudentCourses();
      }
      return next;
    });
  };

  const focusMenuItem = (menuContainerRef, index = 0) => {
    requestAnimationFrame(() => {
      const items = menuContainerRef.current?.querySelectorAll('[role="menuitem"]');
      if (items && items.length > 0) {
        const targetIdx = index < 0 ? items.length - 1 : Math.min(index, items.length - 1);
        items[targetIdx].focus();
      }
    });
  };

  const handleMenuListKeyDown = (e, menuContainerRef, triggerRef) => {
    const items = Array.from(menuContainerRef.current?.querySelectorAll('[role="menuitem"]') || []);
    if (!items.length) return;
    const currentIdx = items.indexOf(document.activeElement);

    if (e.key === "ArrowDown") {
      e.preventDefault();
      const next = currentIdx < 0 ? 0 : (currentIdx + 1) % items.length;
      items[next].focus();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      const prev = currentIdx <= 0 ? items.length - 1 : currentIdx - 1;
      items[prev].focus();
    } else if (e.key === "Home") {
      e.preventDefault();
      items[0].focus();
    } else if (e.key === "End") {
      e.preventDefault();
      items[items.length - 1].focus();
    } else if (e.key === "Tab") {
      setOpenMenu(null);
    } else if (e.key === "Escape") {
      e.preventDefault();
      setOpenMenu(null);
      triggerRef.current?.focus();
    }
  };

  const handleTriggerKeyDown = (e, menuName, menuContainerRef) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (menuName === "courses" && (!coursesFetchedRef.current || coursesError)) {
        fetchStudentCourses();
      }
      setOpenMenu(menuName);
      focusMenuItem(menuContainerRef, 0);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      if (menuName === "courses" && (!coursesFetchedRef.current || coursesError)) {
        fetchStudentCourses();
      }
      setOpenMenu(menuName);
      focusMenuItem(menuContainerRef, -1);
    }
  };

  const handleLogout = () => {
    setOpenMenu(null);
    logout();
    navigate("/login");
  };

  const isCoursesRoute =
    location.pathname === "/student/courses" ||
    location.pathname.startsWith("/student/courses/");

  const inlineItems = navItems.slice(0, visibleCount);
  const overflowItems = navItems.slice(visibleCount);
  const overflowHasActive = overflowItems.some((item) =>
    item.isCoursesDropdown ? isCoursesRoute : location.pathname === item.to
  );
  const homePath = navItems[0]?.to || "/";

  const renderCoursesMenuBody = () => (
    <>
      {coursesLoading && coursesList.length === 0 ? (
        <div className="nav-course-status" role="status">
          Loading courses...
        </div>
      ) : coursesError ? (
        <div className="nav-course-status nav-course-error" role="alert">
          <span>{coursesError}</span>
          <button
            type="button"
            role="menuitem"
            className="btn btn-secondary btn-sm"
            onClick={fetchStudentCourses}
          >
            Retry
          </button>
        </div>
      ) : coursesList.length === 0 ? (
        <div className="nav-course-status">No courses yet</div>
      ) : (
        <div className="nav-courses-scroll">
          {coursesList.map((course) => {
            const pct = course.completion_percentage ?? 0;
            const coursePath = `/student/courses/${course.id}`;
            return (
              <NavLink
                key={course.id}
                to={coursePath}
                role="menuitem"
                onClick={() => setOpenMenu(null)}
                className={({ isActive }) =>
                  `nav-dropdown-item nav-course-item ${isActive ? "active" : ""}`
                }
              >
                <span className="nav-course-title">{course.title}</span>
                <span className="nav-course-progress">{pct}%</span>
              </NavLink>
            );
          })}
        </div>
      )}

      <div className="nav-dropdown-divider" />
      <NavLink
        to="/student/courses"
        end
        role="menuitem"
        onClick={() => setOpenMenu(null)}
        className={({ isActive }) => `nav-dropdown-item nav-view-all ${isActive ? "active" : ""}`}
      >
        <BookOpen size={15} />
        <span>View all courses</span>
      </NavLink>
    </>
  );

  return (
    <div className="app-shell">
      <header ref={navbarRef} className="navbar">
        <div className="navbar-inner">
          {/* Left: Brand */}
          <NavLink to={homePath} className="navbar-brand" onClick={() => setOpenMenu(null)}>
            <div className="brand-icon">A</div>
            <div className="navbar-brand-text">
              <div className="brand-title">Aspiro AI</div>
            </div>
          </NavLink>

          {/* Middle: Desktop Role Links + Courses Dropdown + "More" Overflow */}
          <nav ref={navCenterRef} className="navbar-center" aria-label="Primary Navigation">
            <div className="navbar-links">
              {inlineItems.map((item) => {
                const Icon = item.icon;
                if (item.isCoursesDropdown) {
                  return (
                    <div key={item.to} className="nav-dropdown-wrap">
                      <button
                        ref={coursesBtnRef}
                        type="button"
                        className={`nav-link ${
                          isCoursesRoute || openMenu === "courses" ? "active" : ""
                        }`}
                        aria-haspopup="menu"
                        aria-expanded={openMenu === "courses"}
                        onClick={toggleCoursesMenu}
                        onKeyDown={(e) => handleTriggerKeyDown(e, "courses", coursesMenuRef)}
                      >
                        <Icon size={16} />
                        <span>{item.label}</span>
                        <ChevronDown size={14} />
                      </button>

                      {openMenu === "courses" && (
                        <div
                          ref={coursesMenuRef}
                          className="nav-dropdown nav-courses-dropdown"
                          role="menu"
                          aria-label="Courses menu"
                          onKeyDown={(e) => handleMenuListKeyDown(e, coursesMenuRef, coursesBtnRef)}
                        >
                          {renderCoursesMenuBody()}
                        </div>
                      )}
                    </div>
                  );
                }

                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                  >
                    <Icon size={16} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}

              {overflowItems.length > 0 && (
                <div className="nav-dropdown-wrap">
                  <button
                    ref={moreBtnRef}
                    type="button"
                    className={`nav-link nav-more-btn ${
                      openMenu === "more" || overflowHasActive ? "active" : ""
                    }`}
                    aria-haspopup="menu"
                    aria-expanded={openMenu === "more"}
                    onClick={() => setOpenMenu((m) => (m === "more" ? null : "more"))}
                    onKeyDown={(e) => handleTriggerKeyDown(e, "more", moreMenuRef)}
                  >
                    <span>More</span>
                    <ChevronDown size={15} />
                  </button>

                  {openMenu === "more" && (
                    <div
                      ref={moreMenuRef}
                      className="nav-dropdown"
                      role="menu"
                      aria-label="More navigation links"
                      onKeyDown={(e) => handleMenuListKeyDown(e, moreMenuRef, moreBtnRef)}
                    >
                      {overflowItems.map((item) => {
                        const Icon = item.icon;
                        return (
                          <NavLink
                            key={item.to}
                            to={item.to}
                            role="menuitem"
                            onClick={() => setOpenMenu(null)}
                            className={({ isActive }) => `nav-dropdown-item ${isActive ? "active" : ""}`}
                          >
                            <Icon size={16} />
                            <span>{item.label}</span>
                          </NavLink>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Hidden measurement row to calculate exact fit without line-wrapping */}
            <div className="navbar-measure-row" aria-hidden="true">
              {navItems.map((item, idx) => {
                const Icon = item.icon;
                return (
                  <span
                    key={item.to}
                    ref={(el) => {
                      measureItemRefs.current[idx] = el;
                    }}
                    className="nav-link"
                  >
                    <Icon size={16} />
                    <span>{item.label}</span>
                    {item.isCoursesDropdown && <ChevronDown size={14} />}
                  </span>
                );
              })}
              <span ref={moreMeasureRef} className="nav-link">
                <span>More</span>
                <ChevronDown size={15} />
              </span>
            </div>
          </nav>

          {/* Right: User Menu & Mobile Hamburger */}
          <div className="navbar-right">
            <div className="nav-dropdown-wrap">
              <button
                ref={userBtnRef}
                type="button"
                className={`user-menu-btn ${openMenu === "user" ? "open" : ""}`}
                aria-haspopup="menu"
                aria-expanded={openMenu === "user"}
                aria-label="User menu"
                onClick={() => setOpenMenu((m) => (m === "user" ? null : "user"))}
                onKeyDown={(e) => handleTriggerKeyDown(e, "user", userMenuRef)}
              >
                <span className="user-avatar" aria-hidden="true">
                  {getInitials(user?.full_name)}
                </span>
                <span className="user-menu-meta">
                  <span className="user-menu-name">{user?.full_name || "Account"}</span>
                  <span className="user-menu-role">{user?.role}</span>
                </span>
                <ChevronDown size={15} className="user-menu-caret" />
              </button>

              {openMenu === "user" && (
                <div
                  ref={userMenuRef}
                  className="nav-dropdown nav-dropdown-right user-dropdown"
                  role="menu"
                  aria-label="User account menu"
                  onKeyDown={(e) => handleMenuListKeyDown(e, userMenuRef, userBtnRef)}
                >
                  <div className="user-dropdown-header">
                    <div className="user-dropdown-name">{user?.full_name}</div>
                    {user?.email && <div className="user-dropdown-email">{user.email}</div>}
                    <span className="badge badge-primary" style={{ marginTop: 6 }}>
                      {user?.role}
                    </span>
                  </div>

                  {user?.role === "student" && (
                    <NavLink
                      to="/student/profile"
                      role="menuitem"
                      onClick={() => setOpenMenu(null)}
                      className={({ isActive }) => `nav-dropdown-item ${isActive ? "active" : ""}`}
                    >
                      <UserCircle size={16} />
                      <span>Profile</span>
                    </NavLink>
                  )}

                  <button
                    type="button"
                    role="menuitem"
                    onClick={handleLogout}
                    className="nav-dropdown-item nav-dropdown-danger"
                  >
                    <LogOut size={16} />
                    <span>Sign Out</span>
                  </button>
                </div>
              )}
            </div>

            <button
              ref={mobileBtnRef}
              type="button"
              className="navbar-hamburger"
              aria-label={openMenu === "mobile" ? "Close navigation menu" : "Open navigation menu"}
              aria-expanded={openMenu === "mobile"}
              aria-controls="mobile-nav-panel"
              onClick={() => setOpenMenu((m) => (m === "mobile" ? null : "mobile"))}
              onKeyDown={(e) => handleTriggerKeyDown(e, "mobile", mobileMenuRef)}
            >
              {openMenu === "mobile" ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
        </div>

        {/* Mobile/Tablet Hamburger Menu Panel */}
        {openMenu === "mobile" && (
          <nav
            id="mobile-nav-panel"
            ref={mobileMenuRef}
            className="mobile-nav-panel"
            role="menu"
            aria-label="Mobile Navigation"
            onKeyDown={(e) => handleMenuListKeyDown(e, mobileMenuRef, mobileBtnRef)}
          >
            {navItems.map((item) => {
              const Icon = item.icon;
              if (item.isCoursesDropdown) {
                return (
                  <div key={item.to} className="mobile-courses-group">
                    <button
                      type="button"
                      role="menuitem"
                      aria-expanded={mobileCoursesOpen}
                      onClick={toggleMobileCourses}
                      className={`mobile-nav-link mobile-courses-toggle ${
                        isCoursesRoute ? "active" : ""
                      }`}
                    >
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
                        <Icon size={17} />
                        <span>{item.label}</span>
                      </span>
                      <ChevronDown
                        size={16}
                        style={{
                          transform: mobileCoursesOpen ? "rotate(180deg)" : "none",
                          transition: "transform 0.15s ease",
                        }}
                      />
                    </button>

                    {mobileCoursesOpen && (
                      <div className="mobile-courses-submenu">
                        {renderCoursesMenuBody()}
                      </div>
                    )}
                  </div>
                );
              }

              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  role="menuitem"
                  onClick={() => setOpenMenu(null)}
                  className={({ isActive }) => `mobile-nav-link ${isActive ? "active" : ""}`}
                >
                  <Icon size={17} />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>
        )}
      </header>

      {/* Scrollable Content Region Below Fixed Navbar */}
      <div ref={mainAreaRef} className="main-area">
        <main className="page-content">
          {title && <h1 className="sr-only">{title}</h1>}
          {children}
        </main>
      </div>
    </div>
  );
}
