"""Stage 6 Visualize: 3 static PNG graphs and 2 Plotly animations (Play/Pause)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
from .config import OUT_STATIC, OUT_ANIM, LOW_DO
from .stats import risk_by_hour

COL = {"Pond 3": "#1b6ca8", "Pond 4": "#d9822b"}


def _style():
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": .25, "figure.dpi": 150})


def graph_hist(df):
    _style()
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    bins = np.linspace(0, 20, 41)
    for pond, g in df.groupby("pond"):
        ax.hist(g["do"], bins=bins, alpha=.55, color=COL[pond], label=pond, density=True)
    ax.axvline(LOW_DO, color="#b00020", ls="--", lw=1.4, label=f"Low-DO threshold {LOW_DO:g} mg/L")
    ax.set(xlabel="Dissolved oxygen (mg/L)", ylabel="Density", title="Distribution of dissolved oxygen")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT_STATIC / "fig1_do_histogram.png"); plt.close(fig)


def graph_box(df):
    _style()
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    names = sorted(df["pond"].unique())
    bp = ax.boxplot([df.loc[df.pond == n, "do"] for n in names], tick_labels=names, patch_artist=True,
                    flierprops={"markersize": 2, "alpha": .4})
    for patch, n in zip(bp["boxes"], names):
        patch.set_facecolor(COL[n]); patch.set_alpha(.6)
    ax.axhline(LOW_DO, color="#b00020", ls="--", lw=1.4)
    ax.set(ylabel="Dissolved oxygen (mg/L)", title="DO by pond with IQR-rule outliers")
    fig.tight_layout(); fig.savefig(OUT_STATIC / "fig2_do_boxplot.png"); plt.close(fig)


def graph_risk(h):
    _style()
    r = risk_by_hour(h)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for pond in r.columns:
        ax.plot(r.index, r[pond], marker="o", ms=3.5, color=COL[pond], label=pond)
    ax.set(xlabel="Hour of day", ylabel="Hours with mean DO < 3 mg/L (%)",
           title="Diurnal risk of low dissolved oxygen", xticks=range(0, 24, 3))
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT_STATIC / "fig3_risk_by_hour.png"); plt.close(fig)


def _buttons(frame_ms=350):
    play = dict(label="Play", method="animate",
                args=[None, {"frame": {"duration": frame_ms, "redraw": True}, "fromcurrent": True,
                             "transition": {"duration": 0}}])
    pause = dict(label="Pause", method="animate",
                 args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate",
                                "transition": {"duration": 0}}])
    return [dict(type="buttons", direction="left", x=0.0, y=-0.18, buttons=[play, pause])]


def anim_daily_profile(h):
    """Animation 1: the 24 h DO curve of each pond, one frame per calendar day."""
    days = sorted(h["date"].unique())
    def traces(d):
        out = []
        for pond in sorted(h["pond"].unique()):
            g = h[(h.pond == pond) & (h.date == d)].sort_values("hour")
            out.append(go.Scatter(x=g["hour"], y=g["do"], mode="lines+markers", name=pond,
                                  line=dict(color=COL[pond], width=2)))
        return out
    fig = go.Figure(data=traces(days[0]), frames=[go.Frame(data=traces(d), name=str(d)) for d in days])
    fig.add_hline(y=LOW_DO, line_dash="dash", line_color="#b00020", annotation_text="3 mg/L threshold")
    fig.update_layout(title="Daily dissolved-oxygen profile (one frame per day)",
                      xaxis=dict(title="Hour of day", range=[0, 23]),
                      yaxis=dict(title="Dissolved oxygen (mg/L)", range=[0, 14]),
                      updatemenus=_buttons(),
                      sliders=[dict(steps=[dict(method="animate", label=str(d)[5:],
                                                args=[[str(d)], {"mode": "immediate", "frame": {"duration": 0, "redraw": True}}])
                                           for d in days], x=0.2, len=0.8, y=-0.1)],
                      margin=dict(b=110), template="plotly_white")
    fig.write_html(OUT_ANIM / "anim1_daily_profile.html", include_plotlyjs=True, full_html=True, auto_play=False)


def anim_do_temp(h):
    """Animation 2: DO against temperature, hourly points, one frame per week."""
    wk = h["time"].dt.to_period("W").astype(str)
    weeks = sorted(wk.unique())
    def traces(w):
        out = []
        for pond in sorted(h["pond"].unique()):
            g = h[(h.pond == pond) & (wk == w)]
            out.append(go.Scatter(x=g["temperature"], y=g["do"], mode="markers", name=pond,
                                  marker=dict(color=COL[pond], size=6, opacity=.6)))
        return out
    fig = go.Figure(data=traces(weeks[0]), frames=[go.Frame(data=traces(w), name=w) for w in weeks])
    fig.add_hline(y=LOW_DO, line_dash="dash", line_color="#b00020")
    t0, t1 = float(h["temperature"].min()) - .5, float(h["temperature"].max()) + .5
    fig.update_layout(title="Dissolved oxygen vs temperature (one frame per week)",
                      xaxis=dict(title="Temperature (C)", range=[t0, t1]),
                      yaxis=dict(title="Dissolved oxygen (mg/L)", range=[0, 14]),
                      updatemenus=_buttons(500),
                      sliders=[dict(steps=[dict(method="animate", label=w[:10],
                                                args=[[w], {"mode": "immediate", "frame": {"duration": 0, "redraw": True}}])
                                           for w in weeks], x=0.2, len=0.8, y=-0.1)],
                      margin=dict(b=110), template="plotly_white")
    fig.write_html(OUT_ANIM / "anim2_do_vs_temperature.html", include_plotlyjs=True, full_html=True, auto_play=False)


def frame_png(h):
    """Representative animation frames for the paper (static captures of anim 1)."""
    _style()
    days = sorted(h["date"].unique())
    pick = [days[0], days[len(days) // 2], days[-1]]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.4), sharey=True)
    for ax, d in zip(axs, pick):
        for pond in sorted(h["pond"].unique()):
            g = h[(h.pond == pond) & (h.date == d)].sort_values("hour")
            ax.plot(g["hour"], g["do"], color=COL[pond], label=pond)
        ax.axhline(LOW_DO, color="#b00020", ls="--", lw=1)
        ax.set(title=str(d), xlabel="Hour")
    axs[0].set_ylabel("DO (mg/L)"); axs[0].legend(frameon=False, fontsize=7)
    fig.tight_layout(); fig.savefig(OUT_STATIC / "fig4_animation_frames.png"); plt.close(fig)
