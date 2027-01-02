/*
 * einstein_scalar.c
 *
 * 1+1D Spherically Symmetric Multi-Field Einstein-Massless-Scalar Numerical
 * Relativity Engine in polar-areal coordinates (Choptuik 1993, PRL 70, 9):
 *
 *   ds^2 = -alpha(t,r)^2 dt^2 + a(t,r)^2 dr^2 + r^2 dOmega^2
 *
 * Energy-conserving staggered spherical discretization:
 *   - Pi^(m)_i        lives at cell centers     r_c[i] = (i + 0.5) * dr, i = 0..N-1
 *   - Phi^(m)_i       lives at cell interfaces  r_f[i] = (i + 1.0) * dr, i = 0..N-1
 *     (with exact regularity Phi^(m)(r=0) = 0 at the origin interface r = 0).
 *
 * In Minkowski spacetime (a = alpha = 1), the discrete energy
 *   E = 0.5 * sum_i W_i Pi_i^2 + 0.5 * sum_i (r_f[i]^2 * dr) Phi_i^2
 * where W_i = (r_f[i]^3 - r_f[i-1]^3) / 3 is conserved identically by the
 * spatial operator (all interior eigenvalues are purely imaginary; zero origin
 * instability).
 *
 * Exact Einstein Constraint ODEs (G = c = 1):
 *   d_r ln(a)       = (1 - a^2) / (2 r) + 2 pi r * sum_m ( (Phi^(m))^2 + (Pi^(m))^2 )
 *   d_r ln(alpha/a) = (a^2 - 1) / r
 *   with regularity a(0) = 1 and Schwarzschild outer boundary alpha(R) = 1/a(R).
 *
 * Exact Misner-Sharp mass and compactness:
 *   m(t,r) = (r / 2) * (1 - 1 / a(t,r)^2)
 *   C(t,r) = 2 m(t,r) / r = 1 - 1 / a(t,r)^2
 */

#include <math.h>
#include <stdlib.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

typedef struct {
    int horizon_formed;
    double horizon_time;
    double max_compactness;
    double min_lapse;
    double initial_adm_mass;
    double final_adm_mass;
    double max_adm_rel_drift;
    int steps_taken;
    double peak_field_det;
    double peak_time_det;
    int clamp_activations;
} SimResult;

/* Solve exact Einstein constraints on cell centers r_c and interpolate ratio to faces r_f */
static void solve_constraints_staggered(
    int N,
    int M,
    double dr,
    const double *r_c,
    const double *Phi, /* size M * N, located at r_f[i] = (i+1)*dr */
    const double *Pi,  /* size M * N, located at r_c[i] = (i+0.5)*dr */
    double *A_log,     /* at r_c[i] */
    double *B_log,     /* at r_c[i] */
    double *ratio_c,   /* alpha/a at r_c[i] */
    double *ratio_f,   /* alpha/a at r_f[i] */
    double *alpha_c,   /* alpha at r_c[i] */
    double *out_max_C,
    double *out_min_alpha,
    double *out_adm_mass,
    int *out_clamps
) {
    /* Helper: Phi interpolated to cell center r_c[i] is 0.5*(Phi_{i-1} + Phi_i), with Phi_{-1}=0 */
    double r0 = r_c[0];
    double rho0 = 0.0;
    for (int m = 0; m < M; ++m) {
        double ph_c = 0.5 * Phi[m * N + 0];
        double pi_c = Pi[m * N + 0];
        rho0 += ph_c * ph_c + pi_c * pi_c;
    }
    double A = (2.0 * M_PI / 3.0) * rho0 * r0 * r0;
    if (A < 0.0) A = 0.0;
    if (A > 4.5) { A = 4.5; (*out_clamps)++; }
    A_log[0] = A;

    /* Heun / RK2 integration of dA/dr = (1 - exp(2A))/(2r) + 2*pi*r*S(r) */
    for (int i = 0; i < N - 1; ++i) {
        double ri = r_c[i];
        double rip1 = r_c[i + 1];
        double Ai = A_log[i];
        double e2Ai = exp(2.0 * Ai);

        double rho_i = 0.0, rho_p = 0.0;
        for (int m = 0; m < M; ++m) {
            const double *Ph = Phi + m * N;
            const double *P  = Pi  + m * N;
            double ph_i = (i == 0) ? (0.5 * Ph[0]) : (0.5 * (Ph[i - 1] + Ph[i]));
            double ph_p = 0.5 * (Ph[i] + Ph[i + 1]);
            rho_i += ph_i * ph_i + P[i] * P[i];
            rho_p += ph_p * ph_p + P[i + 1] * P[i + 1];
        }

        double k1 = (1.0 - e2Ai) / (2.0 * ri) + 2.0 * M_PI * ri * rho_i;
        double A_pred = Ai + dr * k1;
        if (A_pred < 0.0) A_pred = 0.0;
        if (A_pred > 4.5) { A_pred = 4.5; (*out_clamps)++; }

        double e2Ap = exp(2.0 * A_pred);
        double k2 = (1.0 - e2Ap) / (2.0 * rip1) + 2.0 * M_PI * rip1 * rho_p;

        double Anext = Ai + 0.5 * dr * (k1 + k2);
        if (Anext < 0.0) Anext = 0.0;
        if (Anext > 4.5) { Anext = 4.5; (*out_clamps)++; }
        A_log[i + 1] = Anext;
    }

    /* Integrate B = ln(alpha/a): dB/dr = (exp(2A) - 1) / r */
    B_log[0] = 0.0;
    for (int i = 0; i < N - 1; ++i) {
        double f_i = (exp(2.0 * A_log[i]) - 1.0) / r_c[i];
        double f_p = (exp(2.0 * A_log[i + 1]) - 1.0) / r_c[i + 1];
        B_log[i + 1] = B_log[i] + 0.5 * dr * (f_i + f_p);
    }

    double shift = -B_log[N - 1] - 2.0 * A_log[N - 1];
    double max_C = 0.0;
    double min_al = 1.0e9;

    for (int i = 0; i < N; ++i) {
        double Bi = B_log[i] + shift;
        double Ai = A_log[i];
        B_log[i] = Bi;
        ratio_c[i] = exp(Bi);
        double al = exp(Bi + Ai);
        alpha_c[i] = al;
        double C = 1.0 - exp(-2.0 * Ai);
        if (C > max_C) max_C = C;
        if (al < min_al) min_al = al;
    }

    /* Interpolate ratio = alpha/a to faces r_f[i] = (i+1)*dr */
    for (int i = 0; i < N - 1; ++i) {
        ratio_f[i] = 0.5 * (ratio_c[i] + ratio_c[i + 1]);
    }
    ratio_f[N - 1] = ratio_c[N - 1];

    double C_outer = 1.0 - exp(-2.0 * A_log[N - 1]);
    *out_max_C = max_C;
    *out_min_alpha = min_al;
    *out_adm_mass = 0.5 * r_c[N - 1] * C_outer;
}

/* Energy-conserving staggered spherical spatial operator */
static void compute_rhs_staggered(
    int N,
    double dr,
    double ko_eps,
    const double *r_c,
    const double *r_f,
    const double *inv_dr3,
    const double *Phi,     /* at r_f[i] = (i+1)*dr */
    const double *Pi,      /* at r_c[i] = (i+0.5)*dr */
    const double *ratio_c, /* at r_c[i] */
    const double *ratio_f, /* at r_f[i] */
    double *rhs_Phi,
    double *rhs_Pi
) {
    /* d_t Pi_i = 3 / (r_f[i]^3 - r_f[i-1]^3) * (r_f[i]^2 * ratio_f[i] * Phi_i - r_f[i-1]^2 * ratio_f[i-1] * Phi_{i-1}) */
    for (int i = 0; i < N - 1; ++i) {
        double flux_r = r_f[i] * r_f[i] * ratio_f[i] * Phi[i];
        double flux_l = (i == 0) ? 0.0 : (r_f[i - 1] * r_f[i - 1] * ratio_f[i - 1] * Phi[i - 1]);
        rhs_Pi[i] = 3.0 * (flux_r - flux_l) * inv_dr3[i];
    }

    /* d_t Phi_i (at r_f[i]) = (ratio_c[i+1]*Pi_{i+1} - ratio_c[i]*Pi_i) / dr */
    for (int i = 0; i < N - 1; ++i) {
        rhs_Phi[i] = (ratio_c[i + 1] * Pi[i + 1] - ratio_c[i] * Pi[i]) / dr;
    }

    /* Outer boundary (i = N - 1): outgoing spherical Sommerfeld condition */
    {
        int i = N - 1;
        double c_out_c = ratio_c[i];
        double c_out_f = ratio_f[i];
        rhs_Pi[i]  = -c_out_c * ((Pi[i]  - Pi[i - 1])  / dr + Pi[i]  / r_c[i]);
        rhs_Phi[i] = -c_out_f * ((Phi[i] - Phi[i - 1]) / dr + Phi[i] / r_f[i]);
    }

    /* Optional tiny 4th-order Kreiss-Oliger dissipation strictly in interior (i >= 2..N-3) */
    if (ko_eps > 0.0) {
        double coeff = -ko_eps / (16.0 * dr);
        for (int i = 2; i < N - 3; ++i) {
            double d4_pi  = Pi[i - 2]  - 4.0 * Pi[i - 1]  + 6.0 * Pi[i]  - 4.0 * Pi[i + 1]  + Pi[i + 2];
            double d4_phi = Phi[i - 2] - 4.0 * Phi[i - 1] + 6.0 * Phi[i] - 4.0 * Phi[i + 1] + Phi[i + 2];
            rhs_Pi[i]  += coeff * d4_pi;
            rhs_Phi[i] += coeff * d4_phi;
        }
    }
}

/* Exact discrete Minkowski energy conserved by the staggered interior operator */
static double compute_flat_energy(
    int N,
    int M,
    double dr,
    const double *r_f,
    const double *inv_dr3,
    const double *Phi,
    const double *Pi
) {
    double e_sum = 0.0;
    for (int m = 0; m < M; ++m) {
        const double *Ph = Phi + m * N;
        const double *P  = Pi  + m * N;
        for (int i = 0; i < N; ++i) {
            double W_i = 1.0 / (3.0 * inv_dr3[i]);
            e_sum += W_i * P[i] * P[i];
            if (i < N - 1) {
                e_sum += r_f[i] * r_f[i] * dr * Ph[i] * Ph[i];
            }
        }
    }
    return 2.0 * M_PI * e_sum;
}

void run_multichannel_wave_train(
    int N,
    int M,
    double r_max,
    double cfl,
    double t_end,
    double c_ah,
    double ko_eps,
    int n_packets_per_ch,
    const double *pkt_amp,
    const double *pkt_r0,
    const double *pkt_sigma,
    double r_det,
    int n_readouts,
    const double *read_t_start,
    const double *read_t_end,
    double *out_readout,
    double *out_peak_t,
    SimResult *res,
    int flat_space
) {
    double dr = r_max / (double)N;
    double dt = cfl * dr;
    int max_steps = (int)ceil(t_end / dt);
    size_t MN = (size_t)M * (size_t)N;

    double *r_c     = (double *)malloc(N * sizeof(double));
    double *r_f     = (double *)malloc(N * sizeof(double));
    double *inv_dr3 = (double *)malloc(N * sizeof(double));
    double *Phi     = (double *)calloc(MN, sizeof(double));
    double *Pi      = (double *)calloc(MN, sizeof(double));
    double *phi_det = (double *)calloc(M, sizeof(double));
    double *phi_det_prev = (double *)calloc(M, sizeof(double));

    double *Phi_tmp = (double *)malloc(MN * sizeof(double));
    double *Pi_tmp  = (double *)malloc(MN * sizeof(double));

    double *k1_Phi  = (double *)malloc(MN * sizeof(double));
    double *k1_Pi   = (double *)malloc(MN * sizeof(double));
    double *k2_Phi  = (double *)malloc(MN * sizeof(double));
    double *k2_Pi   = (double *)malloc(MN * sizeof(double));
    double *k3_Phi  = (double *)malloc(MN * sizeof(double));
    double *k3_Pi   = (double *)malloc(MN * sizeof(double));
    double *k4_Phi  = (double *)malloc(MN * sizeof(double));
    double *k4_Pi   = (double *)malloc(MN * sizeof(double));

    double *k1_det  = (double *)malloc(M * sizeof(double));
    double *k2_det  = (double *)malloc(M * sizeof(double));
    double *k3_det  = (double *)malloc(M * sizeof(double));
    double *k4_det  = (double *)malloc(M * sizeof(double));

    double *A_log   = (double *)malloc(N * sizeof(double));
    double *B_log   = (double *)malloc(N * sizeof(double));
    double *ratio_c = (double *)malloc(N * sizeof(double));
    double *ratio_f = (double *)malloc(N * sizeof(double));
    double *alpha_c = (double *)malloc(N * sizeof(double));

    double *peak_abs = NULL;
    if (n_readouts > 0) {
        peak_abs = (double *)calloc((size_t)M * (size_t)n_readouts, sizeof(double));
        for (int idx = 0; idx < M * n_readouts; ++idx) {
            out_readout[idx] = 0.0;
            out_peak_t[idx] = -1.0;
        }
    }

    for (int i = 0; i < N; ++i) {
        r_c[i] = (i + 0.5) * dr;
        r_f[i] = (i + 1.0) * dr;
        double r_l = i * dr;
        double r_r = (i + 1.0) * dr;
        inv_dr3[i] = 1.0 / (r_r * r_r * r_r - r_l * r_l * r_l);
    }

    /* Locate exact r_det between cell centers r_c[det_idx] and r_c[det_idx + 1] */
    double det_pos = r_det / dr - 0.5;
    int det_idx = (int)floor(det_pos);
    if (det_idx < 0) det_idx = 0;
    if (det_idx >= N - 2) det_idx = N - 2;
    double det_w_hi = (r_det - r_c[det_idx]) / dr;
    if (det_w_hi < 0.0) det_w_hi = 0.0;
    if (det_w_hi > 1.0) det_w_hi = 1.0;
    double det_w_lo = 1.0 - det_w_hi;

    /* Initialize purely ingoing equal-energy spherical wave packets:
     *   Pi  evaluated at cell centers r_c[i]
     *   Phi evaluated at cell faces   r_f[i]
     */
    for (int m = 0; m < M; ++m) {
        for (int i = 0; i < N; ++i) {
            double rc = r_c[i];
            double rf = r_f[i];
            double u_c = 0.0, du_c = 0.0;
            double u_f = 0.0, du_f = 0.0;
            for (int p = 0; p < n_packets_per_ch; ++p) {
                double amp = pkt_amp[m * n_packets_per_ch + p];
                double r0  = pkt_r0[p];
                double sig = pkt_sigma[p];

                double zc = (rc - r0) / sig;
                double gc = amp * exp(-zc * zc);
                u_c  += gc;
                du_c += -2.0 * (rc - r0) / (sig * sig) * gc;

                double zf = (rf - r0) / sig;
                double gf = amp * exp(-zf * zf);
                u_f  += gf;
                du_f += -2.0 * (rf - r0) / (sig * sig) * gf;
            }
            Pi[m * N + i]  = du_c / rc;
            Phi[m * N + i] = du_f / rf - u_f / (rf * rf);
        }
        /* Evaluate initial phi_det[m] at exact r_det */
        double u_det = 0.0;
        for (int p = 0; p < n_packets_per_ch; ++p) {
            double amp = pkt_amp[m * n_packets_per_ch + p];
            double r0  = pkt_r0[p];
            double sig = pkt_sigma[p];
            double zd = (r_det - r0) / sig;
            u_det += amp * exp(-zd * zd);
        }
        phi_det[m] = u_det / r_det;
    }

    double max_C_now = 0.0, min_al_now = 1.0, adm_now = 0.0;
    int clamp_count = 0;
    if (flat_space) {
        for (int i = 0; i < N; ++i) {
            A_log[i] = 0.0; B_log[i] = 0.0;
            ratio_c[i] = 1.0; ratio_f[i] = 1.0; alpha_c[i] = 1.0;
        }
        adm_now = compute_flat_energy(N, M, dr, r_f, inv_dr3, Phi, Pi);
    } else {
        solve_constraints_staggered(N, M, dr, r_c, Phi, Pi, A_log, B_log,
                                    ratio_c, ratio_f, alpha_c,
                                    &max_C_now, &min_al_now, &adm_now, &clamp_count);
    }

    res->horizon_formed = 0;
    res->horizon_time = -1.0;
    res->max_compactness = max_C_now;
    res->min_lapse = min_al_now;
    res->initial_adm_mass = adm_now;
    res->final_adm_mass = adm_now;
    res->max_adm_rel_drift = 0.0;
    res->steps_taken = 0;
    res->peak_field_det = 0.0;
    res->peak_time_det = 0.0;
    res->clamp_activations = clamp_count;

    double t = 0.0;
    for (int step = 0; step < max_steps; ++step) {
        if (!flat_space && max_C_now >= c_ah) {
            res->horizon_formed = 1;
            res->horizon_time = t;
            break;
        }

        if (fabs(phi_det[0]) > fabs(res->peak_field_det)) {
            res->peak_field_det = phi_det[0];
            res->peak_time_det = t;
        }
        for (int m = 0; m < M; ++m) {
            phi_det_prev[m] = phi_det[m];
            double val = phi_det[m];
            for (int k = 0; k < n_readouts; ++k) {
                if (t >= read_t_start[k] && t <= read_t_end[k]) {
                    int idx = m * n_readouts + k;
                    if (fabs(val) > peak_abs[idx]) {
                        peak_abs[idx] = fabs(val);
                        out_peak_t[idx] = t;
                    }
                }
            }
        }

        /* RK4 Stage 1 */
        for (int m = 0; m < M; ++m) {
            compute_rhs_staggered(N, dr, ko_eps, r_c, r_f, inv_dr3,
                                  Phi + m * N, Pi + m * N, ratio_c, ratio_f,
                                  k1_Phi + m * N, k1_Pi + m * N);
            k1_det[m] = det_w_lo * ratio_c[det_idx] * Pi[m * N + det_idx]
                      + det_w_hi * ratio_c[det_idx + 1] * Pi[m * N + det_idx + 1];
        }

        /* RK4 Stage 2 */
        for (size_t idx = 0; idx < MN; ++idx) {
            Phi_tmp[idx] = Phi[idx] + 0.5 * dt * k1_Phi[idx];
            Pi_tmp[idx]  = Pi[idx]  + 0.5 * dt * k1_Pi[idx];
        }
        if (!flat_space) {
            solve_constraints_staggered(N, M, dr, r_c, Phi_tmp, Pi_tmp, A_log, B_log,
                                        ratio_c, ratio_f, alpha_c,
                                        &max_C_now, &min_al_now, &adm_now, &clamp_count);
        }
        for (int m = 0; m < M; ++m) {
            compute_rhs_staggered(N, dr, ko_eps, r_c, r_f, inv_dr3,
                                  Phi_tmp + m * N, Pi_tmp + m * N, ratio_c, ratio_f,
                                  k2_Phi + m * N, k2_Pi + m * N);
            k2_det[m] = det_w_lo * ratio_c[det_idx] * Pi_tmp[m * N + det_idx]
                      + det_w_hi * ratio_c[det_idx + 1] * Pi_tmp[m * N + det_idx + 1];
        }

        /* RK4 Stage 3 */
        for (size_t idx = 0; idx < MN; ++idx) {
            Phi_tmp[idx] = Phi[idx] + 0.5 * dt * k2_Phi[idx];
            Pi_tmp[idx]  = Pi[idx]  + 0.5 * dt * k2_Pi[idx];
        }
        if (!flat_space) {
            solve_constraints_staggered(N, M, dr, r_c, Phi_tmp, Pi_tmp, A_log, B_log,
                                        ratio_c, ratio_f, alpha_c,
                                        &max_C_now, &min_al_now, &adm_now, &clamp_count);
        }
        for (int m = 0; m < M; ++m) {
            compute_rhs_staggered(N, dr, ko_eps, r_c, r_f, inv_dr3,
                                  Phi_tmp + m * N, Pi_tmp + m * N, ratio_c, ratio_f,
                                  k3_Phi + m * N, k3_Pi + m * N);
            k3_det[m] = det_w_lo * ratio_c[det_idx] * Pi_tmp[m * N + det_idx]
                      + det_w_hi * ratio_c[det_idx + 1] * Pi_tmp[m * N + det_idx + 1];
        }

        /* RK4 Stage 4 */
        for (size_t idx = 0; idx < MN; ++idx) {
            Phi_tmp[idx] = Phi[idx] + dt * k3_Phi[idx];
            Pi_tmp[idx]  = Pi[idx]  + dt * k3_Pi[idx];
        }
        if (!flat_space) {
            solve_constraints_staggered(N, M, dr, r_c, Phi_tmp, Pi_tmp, A_log, B_log,
                                        ratio_c, ratio_f, alpha_c,
                                        &max_C_now, &min_al_now, &adm_now, &clamp_count);
        }
        for (int m = 0; m < M; ++m) {
            compute_rhs_staggered(N, dr, ko_eps, r_c, r_f, inv_dr3,
                                  Phi_tmp + m * N, Pi_tmp + m * N, ratio_c, ratio_f,
                                  k4_Phi + m * N, k4_Pi + m * N);
            k4_det[m] = det_w_lo * ratio_c[det_idx] * Pi_tmp[m * N + det_idx]
                      + det_w_hi * ratio_c[det_idx + 1] * Pi_tmp[m * N + det_idx + 1];
        }

        /* Combine RK4 */
        for (size_t idx = 0; idx < MN; ++idx) {
            Phi[idx] += (dt / 6.0) * (k1_Phi[idx] + 2.0 * k2_Phi[idx] + 2.0 * k3_Phi[idx] + k4_Phi[idx]);
            Pi[idx]  += (dt / 6.0) * (k1_Pi[idx]  + 2.0 * k2_Pi[idx]  + 2.0 * k3_Pi[idx]  + k4_Pi[idx]);
        }
        for (int m = 0; m < M; ++m) {
            phi_det[m] += (dt / 6.0) * (k1_det[m] + 2.0 * k2_det[m] + 2.0 * k3_det[m] + k4_det[m]);
        }

        double t_prev = t;
        t += dt;
        res->steps_taken = step + 1;

        /* Trapezoidal window integration over [t_prev, t] clipped to [read_t_start[k], read_t_end[k]] */
        for (int m = 0; m < M; ++m) {
            double v0 = phi_det_prev[m];
            double v1 = phi_det[m];
            for (int k = 0; k < n_readouts; ++k) {
                double a = (t_prev > read_t_start[k]) ? t_prev : read_t_start[k];
                double b = (t < read_t_end[k]) ? t : read_t_end[k];
                if (b > a) {
                    double fa = (a - t_prev) / dt;
                    double fb = (b - t_prev) / dt;
                    double va = v0 + fa * (v1 - v0);
                    double vb = v0 + fb * (v1 - v0);
                    out_readout[m * n_readouts + k] += 0.5 * (va + vb) * (b - a);
                }
            }
        }

        if (flat_space) {
            adm_now = compute_flat_energy(N, M, dr, r_f, inv_dr3, Phi, Pi);
            res->final_adm_mass = adm_now;
            if (res->initial_adm_mass > 1e-12) {
                double rel = fabs(adm_now - res->initial_adm_mass) / res->initial_adm_mass;
                if (rel > res->max_adm_rel_drift) res->max_adm_rel_drift = rel;
            }
        } else {
            solve_constraints_staggered(N, M, dr, r_c, Phi, Pi, A_log, B_log,
                                        ratio_c, ratio_f, alpha_c,
                                        &max_C_now, &min_al_now, &adm_now, &clamp_count);
            res->clamp_activations = clamp_count;
            if (max_C_now > res->max_compactness) res->max_compactness = max_C_now;
            if (min_al_now < res->min_lapse) res->min_lapse = min_al_now;
            res->final_adm_mass = adm_now;
            if (res->initial_adm_mass > 1e-12) {
                double rel = fabs(adm_now - res->initial_adm_mass) / res->initial_adm_mass;
                if (rel > res->max_adm_rel_drift) res->max_adm_rel_drift = rel;
            }
            if (max_C_now >= c_ah) {
                res->horizon_formed = 1;
                res->horizon_time = t;
                break;
            }
        }
    }

    free(r_c); free(r_f); free(inv_dr3); free(Phi); free(Pi); free(phi_det); free(phi_det_prev);
    free(Phi_tmp); free(Pi_tmp);
    free(k1_Phi); free(k1_Pi); free(k2_Phi); free(k2_Pi);
    free(k3_Phi); free(k3_Pi); free(k4_Phi); free(k4_Pi);
    free(k1_det); free(k2_det); free(k3_det); free(k4_det);
    free(A_log); free(B_log); free(ratio_c); free(ratio_f); free(alpha_c);
    if (peak_abs) free(peak_abs);
}
