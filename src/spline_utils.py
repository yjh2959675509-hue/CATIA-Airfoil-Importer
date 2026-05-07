"""Pure-Python cubic spline for airfoil curve fitting (no numpy/scipy)."""


def _tridiag_solve(a, b, c, d):
    """Thomas algorithm for tridiagonal system.  a[0] and c[-1] unused."""
    n = len(d)
    c_prime = [0.0] * (n - 1)
    d_prime = [0.0] * n

    c_prime[0] = c[0] / b[0]
    d_prime[0] = d[0] / b[0]
    for i in range(1, n - 1):
        denom = b[i] - a[i] * c_prime[i - 1]
        c_prime[i] = c[i] / denom
        d_prime[i] = (d[i] - a[i] * d_prime[i - 1]) / denom
    d_prime[n - 1] = (d[n - 1] - a[n - 1] * d_prime[n - 2]) / (
        b[n - 1] - a[n - 1] * c_prime[n - 2]
    )

    x = [0.0] * n
    x[n - 1] = d_prime[n - 1]
    for i in range(n - 2, -1, -1):
        x[i] = d_prime[i] - c_prime[i] * x[i + 1]
    return x


def fit_natural_spline(x_vals, y_vals):
    """Return (a,b,c,d) coefficients for each segment [i, i+1].
    Segment i: S_i(t) = a_i + b_i*(t-x_i) + c_i*(t-x_i)^2 + d_i*(t-x_i)^3
    where t in [x_i, x_{i+1}].
    """
    n = len(x_vals)
    if n < 2:
        return None
    if n == 2:
        h = x_vals[1] - x_vals[0]
        slope = (y_vals[1] - y_vals[0]) / h if h > 0 else 0
        return [(y_vals[0], slope, 0.0, 0.0)]

    h = [x_vals[i + 1] - x_vals[i] for i in range(n - 1)]

    # Build tridiagonal system for second derivatives
    a_diag = [0.0] + [h[i] for i in range(1, n - 1)] + [0.0]  # sub
    b_diag = [1.0] + [2 * (h[i] + h[i + 1]) for i in range(n - 2)] + [1.0]
    c_diag = [0.0] + [h[i] for i in range(n - 2)] + [0.0]  # super

    d_rhs = [0.0]
    for i in range(1, n - 1):
        d_rhs.append(
            3 * (y_vals[i + 1] - y_vals[i]) / h[i]
            - 3 * (y_vals[i] - y_vals[i - 1]) / h[i - 1]
        )
    d_rhs.append(0.0)

    m = _tridiag_solve(a_diag, b_diag, c_diag, d_rhs)

    coefs = []
    for i in range(n - 1):
        hi = h[i]
        a_i = y_vals[i]
        b_i = (y_vals[i + 1] - y_vals[i]) / hi - hi * (2 * m[i] + m[i + 1]) / 6
        c_i = m[i] / 2
        d_i = (m[i + 1] - m[i]) / (6 * hi) if hi > 0 else 0
        coefs.append((a_i, b_i, c_i, d_i))
    return coefs


def _param_distance(x, y):
    """Cumulative chord-length parameterisation."""
    t = [0.0]
    for i in range(1, len(x)):
        dx = x[i] - x[i - 1]
        dy = y[i] - y[i - 1]
        t.append(t[-1] + (dx * dx + dy * dy) ** 0.5)
    return t


def resample_curve(x_vals, y_vals, n_points):
    """Fit spline through (x,y) points, resample to exactly *n_points* evenly-spaced points.
    Returns (new_x, new_y) lists.
    """
    if n_points < 2:
        return [x_vals[0], x_vals[-1]], [y_vals[0], y_vals[-1]]

    # Chord-length parameterisation
    t = _param_distance(x_vals, y_vals)

    # Fit splines x(t) and y(t)
    coefs_x = fit_natural_spline(t, x_vals)
    coefs_y = fit_natural_spline(t, y_vals)
    if coefs_x is None or coefs_y is None:
        return list(x_vals), list(y_vals)

    total_len = t[-1] if t[-1] > 0 else 1.0

    new_x, new_y = [], []
    for i in range(n_points):
        param = (i / (n_points - 1)) * total_len if n_points > 1 else 0

        # Find segment
        seg = 0
        for j in range(len(t) - 1):
            if t[j] <= param <= t[j + 1] + 1e-12:
                seg = j
                break
        else:
            seg = len(t) - 2

        dt = param - t[seg]
        a, b, c, d = coefs_x[seg]
        xp = a + b * dt + c * dt * dt + d * dt * dt * dt
        a, b, c, d = coefs_y[seg]
        yp = a + b * dt + c * dt * dt + d * dt * dt * dt
        new_x.append(xp)
        new_y.append(yp)

    return new_x, new_y
