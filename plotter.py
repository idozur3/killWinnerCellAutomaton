import sys
import os
import pandas as pd
import matplotlib
matplotlib.use("TkAgg")          # interactive backend (needed by the frozen exe)
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from config import GRID_WIDTH, GRID_HEIGHT

CSV_FILE   = "simulation_results.csv"
TOTAL      = GRID_WIDTH * GRID_HEIGHT
COLOR_A    = (0.86, 0.20, 0.20)
COLOR_B    = (0.20, 0.47, 0.86)
COLOR_INH  = (0.45, 0.45, 0.45)



def load_csv(path=CSV_FILE):
    if not os.path.isfile(path):
        raise FileNotFoundError(f"No CSV found at '{path}'. Run a simulation first.")
    df = pd.read_csv(path)

    return df


def get_run_ids(df):
    return sorted(df['Run_ID'].unique())



def plot_run(df, run_id, ax=None, show=True, save_path=None):
    """
    Plot population trajectories for one run_id.
    If ax is given, draw into it (for multi-panel figures).
    """
    data = df[df['Run_ID'] == run_id].copy()
    if data.empty:
        print(f"[Plotter] Run ID '{run_id}' not found in CSV.")
        return

    # Read params from first row
    p_a = data['P_A'].iloc[0]
    p_b = data['P_B'].iloc[0]
    k   = data['K'].iloc[0]
    virus_label = "virus OFF" if int(k) >= 9 else f"K={int(k)}"

    def _first(col, default=0):
        return data[col].iloc[0] if col in data.columns else default
    pA = float(_first('Crowd_P_A')); nA = int(_first('Crowd_N_A'))
    pB = float(_first('Crowd_P_B')); nB = int(_first('Crowd_N_B'))
    parts = []
    if pA > 0: parts.append(f"A:{pA:.2f}@N>={nA}")
    if pB > 0: parts.append(f"B:{pB:.2f}@N>={nB}")
    mort_label = ("  crowd[" + " ".join(parts) + "]") if parts else ""

    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(9, 5))
        fig.patch.set_facecolor('white')

    gens  = data['Generation'].values
    a_pct = data['Strain_A'].values / TOTAL * 100
    b_pct = data['Strain_B'].values / TOTAL * 100
    i_pct = data['Inhibited'].values / TOTAL * 100

    ax.plot(gens, a_pct, color=COLOR_A,   lw=2,   label="Strain A (fast)")
    ax.plot(gens, b_pct, color=COLOR_B,   lw=2,   label="Strain B (slow)")
    ax.plot(gens, i_pct, color=COLOR_INH, lw=1.2,
            linestyle='--', label="Inhibited")

    ax.set_xlabel("Generation", fontweight='bold')
    ax.set_ylabel("Population (% of grid)", fontweight='bold')
    ax.set_title(
        f"Run #{run_id}  |  P_A={p_a}  P_B={p_b}  K={int(k)}{mort_label}  ({virus_label})",
        fontsize=11
    )
    ax.legend(loc='center right', fontsize=9)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.3)

    # Annotate final state
    final_a = a_pct[-1]
    final_b = b_pct[-1]
    ax.annotate(f"A: {final_a:.1f}%", xy=(gens[-1], final_a),
                xytext=(-45, 6), textcoords='offset points',
                color=COLOR_A, fontsize=8)
    ax.annotate(f"B: {final_b:.1f}%", xy=(gens[-1], final_b),
                xytext=(-45, -14), textcoords='offset points',
                color=COLOR_B, fontsize=8)

    if standalone:
        plt.tight_layout()
        if save_path:
            plt.savefig(save_path, dpi=150)
            print(f"[Plotter] Saved to '{save_path}'")
        if show:
            plt.show()
        plt.close()


# ── Multi-run comparison plot ─────────────────────────────────

def plot_all_runs(df, show=True, save_path=None):
    """
    Plot all runs in a grid layout, one panel per run.
    Groups runs by K value and adds a summary title.
    """
    run_ids = get_run_ids(df)
    n = len(run_ids)
    if n == 0:
        print("[Plotter] No runs in CSV.")
        return

    cols = min(n, 3)
    rows = (n + cols - 1) // cols

    fig = plt.figure(figsize=(cols * 6, rows * 4.5))
    fig.patch.set_facecolor('white')
    gs  = gridspec.GridSpec(rows, cols, figure=fig,
                            hspace=0.55, wspace=0.35)

    for i, rid in enumerate(run_ids):
        ax = fig.add_subplot(gs[i // cols, i % cols])
        plot_run(df, rid, ax=ax, show=False)

    # Hide any unused subplots
    for j in range(n, rows * cols):
        fig.add_subplot(gs[j // cols, j % cols]).set_visible(False)

    fig.suptitle("Kill the Winner – All Runs", fontsize=14, fontweight='bold', y=1.01)

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"[Plotter] Saved to '{save_path}'")
    if show:
        plt.show()
    plt.close()



def plot_comparison(df, show=True, save_path=None):
    """
    Side-by-side: last K<9 run (virus ON) vs last K=9 run (virus OFF).
    Ideal for the assignment's required coexistence demonstration.
    """
    virus_on  = df[df['K'] < 9]
    virus_off = df[df['K'] >= 9]

    has_on  = not virus_on.empty
    has_off = not virus_off.empty

    if not has_on and not has_off:
        print("[Plotter] No data to compare.")
        return

    n_panels = int(has_on) + int(has_off)
    fig, axes = plt.subplots(1, n_panels, figsize=(7 * n_panels, 5))
    if n_panels == 1:
        axes = [axes]

    fig.patch.set_facecolor('white')
    panel = 0

    if has_off:
        last_off = virus_off['Run_ID'].iloc[-1]
        plot_run(df, last_off, ax=axes[panel], show=False)
        axes[panel].set_title(
            axes[panel].get_title() + "\n→ A DOMINATES (no virus)",
            fontsize=10)
        panel += 1

    if has_on:
        last_on = virus_on['Run_ID'].iloc[-1]
        plot_run(df, last_on, ax=axes[panel], show=False)
        axes[panel].set_title(
            axes[panel].get_title() + "\n→ COEXISTENCE (virus active)",
            fontsize=10)

    fig.suptitle("Kill the Winner – Baseline vs Coexistence",
                 fontsize=13, fontweight='bold')
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"[Plotter] Saved to '{save_path}'")
    if show:
        plt.show()
    plt.close()


def main():
    try:
        df = load_csv()
    except FileNotFoundError as e:
        print(e)
        sys.exit(1)

    arg = sys.argv[1] if len(sys.argv) > 1 else "last"

    if arg == "all":
        plot_all_runs(df, show=True)
    elif arg == "compare":
        plot_comparison(df, show=True)
    else:
        # Default: plot last run
        run_ids = get_run_ids(df)
        if arg == "last":
            rid = run_ids[-1]
        else:
            # Try to parse as run id
            try:
                rid = int(arg)
            except ValueError:
                rid = arg   # string run id like "full_3"
        plot_run(df, rid, show=True)


if __name__ == "__main__":
    main()