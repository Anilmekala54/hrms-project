import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import AppLayout from './components/layout/AppLayout'
import { SOON_ROUTES } from './components/layout/navConfig'
import { AuthProvider, useAuth } from './context/AuthContext'
import AddEmployee from './pages/AddEmployee'
import AdminDashboard from './pages/AdminDashboard'
import Attendance from './pages/Attendance'
import ChangePassword from './pages/ChangePassword'
import ComingSoon from './pages/ComingSoon'
import Departments from './pages/Departments'
import Designations from './pages/Designations'
import EditEmployee from './pages/EditEmployee'
import EmployeeDashboard from './pages/EmployeeDashboard'
import EmployeeDetails from './pages/EmployeeDetails'
import EmployeeList from './pages/EmployeeList'
import ApplyLeave from './pages/ApplyLeave'
import Holidays from './pages/Holidays'
import LeaveHistory from './pages/LeaveHistory'
import LeaveManagement from './pages/LeaveManagement'
import Login from './pages/Login'
import MyAttendance from './pages/MyAttendance'
import MyProfile from './pages/MyProfile'
import NotFound from './pages/NotFound'
import ProtectedRoute, { homePathFor } from './routes/ProtectedRoute'
import { STAFF_ROLES } from './utils/constants'

const staffSoon = SOON_ROUTES.filter((r) => !r.to.startsWith('/me'))
const employeeSoon = SOON_ROUTES.filter((r) => r.to.startsWith('/me'))

/** "/" sends each user to their own home page. */
function HomeRedirect() {
  const { user } = useAuth()
  return <Navigate to={homePathFor(user)} replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          {/* Reachable while a temporary password is pending; checks sign-in itself */}
          <Route path="/change-password" element={<ChangePassword />} />

          {/* Everything below needs a signed-in user */}
          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route index element={<HomeRedirect />} />

              {/* Admin and HR only */}
              <Route element={<ProtectedRoute roles={STAFF_ROLES} />}>
                <Route path="/admin" element={<AdminDashboard />} />
                <Route path="/employees" element={<EmployeeList />} />
                <Route path="/employees/new" element={<AddEmployee />} />
                <Route path="/employees/:id" element={<EmployeeDetails />} />
                <Route path="/employees/:id/edit" element={<EditEmployee />} />
                <Route path="/departments" element={<Departments />} />
                <Route path="/designations" element={<Designations />} />
                <Route path="/attendance" element={<Attendance />} />
                <Route path="/leave" element={<LeaveManagement />} />
                {staffSoon.map((r) => (
                  <Route key={r.to} path={r.to} element={<ComingSoon title={r.label} />} />
                ))}
              </Route>

              {/* The signed-in employee's own pages */}
              <Route path="/me" element={<EmployeeDashboard />} />
              <Route path="/me/profile" element={<MyProfile />} />
              <Route path="/me/attendance" element={<MyAttendance />} />
              <Route path="/me/leave/apply" element={<ApplyLeave />} />
              <Route path="/me/leave/history" element={<LeaveHistory />} />
              {/* Everyone can see the holiday calendar; only Admin/HR can change it */}
              <Route path="/holidays" element={<Holidays />} />
              {employeeSoon.map((r) => (
                <Route key={r.to} path={r.to} element={<ComingSoon title={r.label} />} />
              ))}
            </Route>
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
