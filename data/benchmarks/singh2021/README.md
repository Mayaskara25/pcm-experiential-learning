# Singh et al. 2021 benchmark (code-to-code)

Source: A. Singh, S. Rangarajan, L. Choobineh, B. Sammakia, "Thermal Management of Electronics During
Continuous and Intermittent Operation Mode Employing PCM-Based Heat Sinks—Numerical Study",
IEEE TCPMT 11(11), 1783–1791, 2021, doi:10.1109/TCPMT.2021.3108054. Read via IEEE Xplore (college access).

Setup taken from the paper:
- Effective medium of n-eicosane + copper fins (parallel arrangement), 2D domain of width 25 mm and height
  l = 2.5, 5 or 10 mm (AR 1:10, 1:5, 2:5); base area 25 x 25 mm used for the heat flux.
- k_eff = k_p phi + k_m (1 - phi); (rho cp)_eff volume-averaged; latent E_eff = L_p phi (phi = PCM volume fraction).
- Table I: n-eicosane k 0.15, rho 769, cp 2460, L 247.3 kJ/kg, T_m 37 C; copper k 387.6, rho 8960, cp 350.
- Mushy range T_m +- 0.5 K. Conduction only. Crank-Nicolson, grid 0.025 mm, dt 0.01 s, MATLAB.
- Heat flux on the bottom wall; convection h = 10 W/m2K on the top wall; side walls adiabatic (Fig. 1c).
- Intermittent (Table III/IV): energy per pulse 125 / 250 / 500 J for l = 2.5 / 5 / 10 mm, t_on = 10, 5, 2 s
  (power = energy / t_on), t_off,h = 2000 / 4000 / 8000 s; also 75 % and 50 % of t_off,h (Fig. 11). 10 cycles.
- Initial temperature 27 C.

Not stated in the text we read: the ambient temperature T_inf (we assume 27 C) and the sides of the
effective-medium domain beyond Fig. 1c. With adiabatic sides and uniform flux the case is 1D.

`fig9_by_eye.csv` holds approximate Fig. 9 values read from the web figure; re-digitize before reporting errors.
