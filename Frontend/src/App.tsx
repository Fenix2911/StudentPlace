import { Outlet, Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { Require } from './components/Require'
import { ApplicationsPage } from './pages/ApplicationsPage'
import { HomePage } from './pages/HomePage'
import { LoginPage } from './pages/LoginPage'
import { ManageNoticePage } from './pages/ManageNoticePage'
import { MyNoticesPage } from './pages/MyNoticesPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { EditNoticePage, NewNoticePage } from './pages/NoticeFormPage'
import { OpportunityPage } from './pages/OpportunityPage'
import { ProfilePage } from './pages/ProfilePage'
import { RegisterPage } from './pages/RegisterPage'
import { StartupPage } from './pages/StartupPage'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="opportunities/:id" element={<OpportunityPage />} />
        <Route path="startups/:id" element={<StartupPage />} />
        <Route
          path="applications"
          element={
            <Require role="student">
              <ApplicationsPage />
            </Require>
          }
        />
        <Route
          path="notices"
          element={
            <Require role="startup">
              <Outlet />
            </Require>
          }
        >
          <Route index element={<MyNoticesPage />} />
          <Route path="new" element={<NewNoticePage />} />
          <Route path=":id" element={<ManageNoticePage />} />
          <Route path=":id/edit" element={<EditNoticePage />} />
        </Route>
        <Route
          path="profile"
          element={
            <Require>
              <ProfilePage />
            </Require>
          }
        />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
