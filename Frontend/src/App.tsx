import { Outlet, Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { Require } from './components/Require'
import { ApplicationsPage } from './pages/ApplicationsPage'
import { ChatPage } from './pages/ChatPage'
import { EditEventPage, NewEventPage } from './pages/EventFormPage'
import { EventPage } from './pages/EventPage'
import { EventsPage } from './pages/EventsPage'
import { HomePage } from './pages/HomePage'
import { LoginPage } from './pages/LoginPage'
import { ManageNoticePage } from './pages/ManageNoticePage'
import { MessagesPage } from './pages/MessagesPage'
import { MyNoticesPage } from './pages/MyNoticesPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { EditNoticePage, NewNoticePage } from './pages/NoticeFormPage'
import { OpportunityPage } from './pages/OpportunityPage'
import { ProfilePage } from './pages/ProfilePage'
import { RegisterPage } from './pages/RegisterPage'
import { StartupPage } from './pages/StartupPage'
import { EditTeamPage, NewTeamPage } from './pages/TeamFormPage'
import { TeamPage } from './pages/TeamPage'
import { TeamsPage } from './pages/TeamsPage'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="opportunities/:id" element={<OpportunityPage />} />
        <Route path="startups/:id" element={<StartupPage />} />
        <Route path="events" element={<EventsPage />} />
        <Route path="events/:id" element={<EventPage />} />
        <Route
          path="events/new"
          element={
            <Require role="startup">
              <NewEventPage />
            </Require>
          }
        />
        <Route
          path="events/:id/edit"
          element={
            <Require role="startup">
              <EditEventPage />
            </Require>
          }
        />
        <Route
          path="applications"
          element={
            <Require role="student">
              <ApplicationsPage />
            </Require>
          }
        />
        <Route
          path="teams"
          element={
            <Require role="student">
              <Outlet />
            </Require>
          }
        >
          <Route index element={<TeamsPage />} />
          <Route path="new" element={<NewTeamPage />} />
          <Route path=":id" element={<TeamPage />} />
          <Route path=":id/edit" element={<EditTeamPage />} />
        </Route>
        <Route
          path="messages"
          element={
            <Require>
              <Outlet />
            </Require>
          }
        >
          <Route index element={<MessagesPage />} />
          <Route path=":id" element={<ChatPage />} />
        </Route>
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
