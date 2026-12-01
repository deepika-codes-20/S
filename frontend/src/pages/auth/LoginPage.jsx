import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Shield, ShieldAlert, Users, Mail, ArrowRight,
  CheckCircle2, AlertCircle, Info, LockKeyhole, Phone, UserRound, Lock
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api, AUTH_TOKEN_KEY } from '../../services/api';

export default function LoginPage() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();

  const [activeRole, setActiveRole] = useState('USER');
  const [mode, setMode] = useState('login');
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  const showFeedback = (type, message) => setFeedback({ type, message });

  const resetMode = (nextMode) => {
    setMode(nextMode);
    setPassword('');
    showFeedback('', '');
  };

  const goToDashboard = (user) => {
    if (user.role === 'ADMIN') navigate('/admin', { replace: true });
    else if (user.role === 'COMMUNITY_RESPONDER') navigate('/community/dashboard', { replace: true });
    else navigate('/dashboard', { replace: true });
  };

  const acceptLogin = async (result) => {
    window.localStorage.setItem(AUTH_TOKEN_KEY, result.token);

    try {
      const user = await refreshUser();
      goToDashboard(user);
    } catch (error) {
      window.localStorage.removeItem(AUTH_TOKEN_KEY);
      throw error;
    }
  };

  const handleLogin = async (event) => {
    event.preventDefault();
    setLoading(true);
    showFeedback('', '');

    try {
      const result = await api.login({
        email: email.trim().toLowerCase(),
        password,
        role: activeRole
      });

      await acceptLogin(result);
    } catch (error) {
      showFeedback(
        'error',
        error.message || 'Login failed. Check your email and password.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleRegistration = async (event) => {
    event.preventDefault();
    setLoading(true);
    showFeedback('', '');

    try {
      const result = await api.register({
        name: name.trim(),
        email: email.trim().toLowerCase(),
        phone: phone.trim(),
        password
      });

      await acceptLogin(result);
    } catch (error) {
      showFeedback(
        'error',
        error.message || 'Could not create your account.'
      );
    } finally {
      setLoading(false);
    }
  };

  const selectRole = (role) => {
    setActiveRole(role);
    setMode('login');
    setPassword('');
    showFeedback('', '');
  };

  const title = mode === 'register'
    ? 'Create your User account'
    : 'Sign in to SheDefender';

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-header">
          <div className="auth-shield-logo"><Shield size={38} /></div>
          <h1 className="auth-title">SheDefender</h1>
          <p className="auth-tagline">“Your Safety. Your Circle. Your Voice.”</p>
          <span className="auth-academic-badge">Secure role-based access</span>
        </div>

        <div className="role-tabs">
          <button
            type="button"
            className={`role-tab-btn ${activeRole === 'USER' ? 'active' : ''}`}
            onClick={() => selectRole('USER')}
          >
            <ShieldAlert size={18} /><span>USER</span>
          </button>

          <button
            type="button"
            className={`role-tab-btn ${activeRole === 'COMMUNITY_RESPONDER' ? 'active' : ''}`}
            onClick={() => selectRole('COMMUNITY_RESPONDER')}
          >
            <Users size={18} /><span>RESPONDER</span>
          </button>

          <button
            type="button"
            className={`role-tab-btn ${activeRole === 'ADMIN' ? 'active' : ''}`}
            onClick={() => selectRole('ADMIN')}
          >
            <LockKeyhole size={18} /><span>ADMIN</span>
          </button>
        </div>

        {activeRole === 'COMMUNITY_RESPONDER' && mode === 'login' && (
          <div className="verification-notice-banner">
            <Info size={16} />
            <div>
              <strong>Responder access</strong>
              <p>
                Use the email and password provided by the SheDefender Admin.
                Admin approval is required before responder access is enabled.
              </p>
            </div>
          </div>
        )}

        {activeRole === 'ADMIN' && mode === 'login' && (
          <div className="verification-notice-banner">
            <Info size={16} />
            <div>
              <strong>Administrator access</strong>
              <p>
                Administrator accounts are provisioned securely by the system owner.
                Public Admin registration is disabled.
              </p>
            </div>
          </div>
        )}

        <h2 className="auth-form-title">{title}</h2>

        {feedback.message && (
          <div className={`feedback-alert ${feedback.type}`}>
            {feedback.type === 'error'
              ? <AlertCircle size={18} />
              : <CheckCircle2 size={18} />}
            <span>{feedback.message}</span>
          </div>
        )}

        {mode === 'login' && (
          <form onSubmit={handleLogin} className="auth-form">
            <div className="form-group">
              <label>Email address</label>
              <div className="input-with-icon">
                <Mail size={18} className="input-icon" />
                <input
                  type="email"
                  required
                  autoComplete="username"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  placeholder="you@example.com"
                />
              </div>
            </div>

            <div className="form-group">
              <label>Password</label>
              <div className="input-with-icon">
                <Lock size={18} className="input-icon" />
                <input
                  type="password"
                  required
                  autoComplete="current-password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="Enter your password"
                />
              </div>
            </div>

            <button
              type="submit"
              className="btn-primary-solid btn-block btn-lg"
              disabled={loading}
            >
              {loading
                ? 'Signing in...'
                : <><span>Sign in</span><ArrowRight size={18} /></>}
            </button>

            {activeRole === 'USER' && (
              <div className="resend-row">
                <span>New to SheDefender?</span>
                <button
                  type="button"
                  className="text-link-btn"
                  onClick={() => resetMode('register')}
                >
                  Create an account
                </button>
              </div>
            )}
          </form>
        )}

        {mode === 'register' && (
          <form onSubmit={handleRegistration} className="auth-form">
            <div className="form-group">
              <label>Full name</label>
              <div className="input-with-icon">
                <UserRound size={18} className="input-icon" />
                <input
                  required
                  maxLength={120}
                  autoComplete="name"
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder="Enter your full name"
                />
              </div>
            </div>

            <div className="form-group">
              <label>Email address</label>
              <div className="input-with-icon">
                <Mail size={18} className="input-icon" />
                <input
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  placeholder="you@example.com"
                />
              </div>
            </div>

            <div className="form-group">
              <label>Phone number</label>
              <div className="input-with-icon">
                <Phone size={18} className="input-icon" />
                <input
                  type="tel"
                  required
                  maxLength={30}
                  value={phone}
                  onChange={e => setPhone(e.target.value)}
                  placeholder="Enter phone number"
                />
              </div>
            </div>

            <div className="form-group">
              <label>Password (minimum 8 characters)</label>
              <div className="input-with-icon">
                <Lock size={18} className="input-icon" />
                <input
                  type="password"
                  minLength={8}
                  maxLength={128}
                  required
                  autoComplete="new-password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="Create a password"
                />
              </div>
            </div>

            <button
              type="submit"
              className="btn-primary-solid btn-block btn-lg"
              disabled={loading}
            >
              {loading
                ? 'Creating account...'
                : <><span>Create account</span><ArrowRight size={18} /></>}
            </button>

            <div className="resend-row">
              <button
                type="button"
                className="text-link-btn"
                onClick={() => resetMode('login')}
              >
                Back to login
              </button>
            </div>
          </form>
        )}

        <p
          className="field-hint"
          style={{ textAlign: 'center', marginTop: 16 }}
        >
          {activeRole === 'ADMIN'
            ? 'Administrator accounts are provisioned securely by the system owner.'
            : activeRole === 'COMMUNITY_RESPONDER'
              ? 'Responder access is controlled by Admin approval.'
              : 'Use your email address and password to access your SheDefender account.'}
        </p>
      </div>
    </div>
  );
}
