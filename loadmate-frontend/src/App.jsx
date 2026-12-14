
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate
} from "react-router-dom";

import CreateOrder from "./pages/farmer/CreateOrder";

import DriverDashboard from "./pages/driver/DriverDashboard";
import AvailableJobs from "./pages/driver/AvailableJobs";
import VehicleProfile from "./pages/driver/VehicleProfile";
import RoleSelectionPage from "./pages/RoleSelectionPage";

import DriverSidebar from "./components/DriverSidebar";

import MyTrips from "./pages/driver/MyTrips";

import DriverProfile from "./pages/driver/DriverProfile";

import LiveTracking from "./pages/farmer/LiveTracking";

import MyOrders from "./pages/farmer/MyOrders";

import FarmerProfile from "./pages/farmer/FarmerProfile";

import Sidebar from "./components/Sidebar";
import FarmerDashboard from "./pages/farmer/FarmerDashboard";

import AdminSidebar from "./components/AdminSidebar";
import AdminDashboard from "./pages/admin/AdminDashboard";

import ManageFarmers from "./pages/admin/ManageFarmers";

import ManageDrivers from "./pages/admin/ManageDrivers";

import ManageOrders from "./pages/admin/ManageOrders";

import LandingPage from "./pages/LandingPage";

import LoginPage from "./pages/LoginPage";

import RegisterPage from "./pages/RegisterPage";

function Placeholder({ title }) {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold">
        {title}
      </h1>
      <p className="text-gray-500 mt-2">
        This page is under development.
      </p>
    </div>
  );
}

function FarmerLayout({ children }) {
  return (
    <div className="min-h-screen flex bg-gray-50">
      <Sidebar />

      <main className="flex-1 min-w-0">
        {children}
      </main>
    </div>
  );
}

function DriverLayout({ children }) {
  return (
    <div className="min-h-screen flex bg-gray-50">
      <DriverSidebar />

      <main className="flex-1 min-w-0">
        {children}
      </main>
    </div>
  );
}

function AdminLayout({ children }) {
  return (
    <div className="flex min-h-screen bg-gray-50">
      <AdminSidebar />

      <main className="flex-1 min-w-0">
        {children}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        
<Route path="/" element={<LandingPage />} />


        <Route
          path="/farmer"
          element={
            <FarmerLayout>
              <FarmerDashboard />
            </FarmerLayout>
          }
        />


<Route
  path="/driver/trips"
  element={
    <DriverLayout>
      <MyTrips />
    </DriverLayout>
  }
/>



<Route
  path="/driver/profile"
  element={
    <DriverLayout>
      <DriverProfile />
    </DriverLayout>
  }
/>


       
<Route
  path="/farmer/create"
  element={
    <FarmerLayout>
      <CreateOrder />
    </FarmerLayout>
  }
/>


       
<Route
  path="/farmer/orders"
  element={
    <FarmerLayout>
      <MyOrders />
    </FarmerLayout>
  }
/>


        
<Route
  path="/farmer/tracking"
  element={
    <FarmerLayout>
      <LiveTracking />
    </FarmerLayout>
  }
/>


        
<Route
  path="/farmer/profile"
  element={
    <FarmerLayout>
      <FarmerProfile />
    </FarmerLayout>
  }
/>


        

<Route path="/login" element={<LoginPage />} />
<Route path="/register" element={<RegisterPage />} />
<Route path="/choose-role" element={<RoleSelectionPage />} />

<Route
  path="/driver"
  element={
    <DriverLayout>
      <DriverDashboard />
    </DriverLayout>
  }
/>

<Route
  path="/driver/jobs"
  element={
    <DriverLayout>
      <AvailableJobs />
    </DriverLayout>
  }
/>

<Route
  path="/driver/vehicle"
  element={
    <DriverLayout>
      <VehicleProfile />
    </DriverLayout>
  }
/>

<Route
  path="/admin"
  element={
    <AdminLayout>
      <AdminDashboard />
    </AdminLayout>
  }
/>


<Route
  path="/admin/farmers"
  element={
    <AdminLayout>
      <ManageFarmers />
    </AdminLayout>
  }
/>



<Route
  path="/admin/drivers"
  element={
    <AdminLayout>
      <ManageDrivers />
    </AdminLayout>
  }
/>



<Route
  path="/admin/orders"
  element={
    <AdminLayout>
      <ManageOrders />
    </AdminLayout>
  }
/>



      </Routes>
    </BrowserRouter>
  );
}
