import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { LayoutDashboard, History, Activity, ShieldCheck, Zap } from 'lucide-react';

const Navbar = () => {
  const location = useLocation();

  const navItems = [
    { name: 'Dashboard', path: '/', icon: LayoutDashboard },
    { name: 'History', path: '/history', icon: History },
  ];

  return (
    <nav className="fixed top-0 left-0 right-0 h-16 bg-white border-b border-gray-200 flex items-center justify-between px-8 z-50">
      <div className="flex items-center space-x-2">
        <div className="bg-primary p-2 rounded-lg">
          <Zap className="w-5 h-5 text-white" />
        </div>
        <span className="text-xl font-bold tracking-tight text-gray-900">ParseFlow AI</span>
      </div>
      <div className="flex items-center space-x-8">
        {navItems.map((item) => (
          <Link
            key={item.path}
            to={item.path}
            className={`flex items-center space-x-2 text-sm font-medium transition-colors hover:text-primary ${
              location.pathname === item.path ? 'text-primary' : 'text-gray-500'
            }`}
          >
            <item.icon className="w-4 h-4" />
            <span>{item.name}</span>
          </Link>
        ))}
      </div>
      <div className="flex items-center space-x-4">
        <div className="flex items-center space-x-1 text-xs text-gray-400 font-medium bg-gray-50 px-3 py-1.5 rounded-full border border-gray-100">
          <Activity className="w-3 h-3 text-green-500" />
          <span>System Online</span>
        </div>
        <div className="flex items-center space-x-1 text-xs text-gray-400 font-medium bg-gray-50 px-3 py-1.5 rounded-full border border-gray-100">
          <ShieldCheck className="w-3 h-3 text-primary" />
          <span>Licensed</span>
        </div>
      </div>
    </nav>
  );
};

const Layout = ({ children }) => {
  return (
    <div className="min-h-screen bg-gray-50 pt-16">
      <Navbar />
      <main className="max-w-7xl mx-auto px-8 py-8">
        {children}
      </main>
    </div>
  );
};

export default Layout;
