
import plotly.express as px


def create_line_chart(df, x, y, title, x_label=None, y_label=None):
    """Create an interactive line chart."""
    fig = px.line(
        df,
        x=x,
        y=y,
        title=title,
        markers=True,
        labels={
            x: x_label or x,
            y: y_label or y
        }
    )

    fig.update_layout(
        template="plotly_white",
        hovermode="x unified"
    )

    return fig


def create_bar_chart(df, x, y, title, x_label=None, y_label=None):
    """Create an interactive bar chart."""
    fig = px.bar(
        df,
        x=x,
        y=y,
        title=title,
        labels={
            x: x_label or x,
            y: y_label or y
        }
    )

    fig.update_layout(
        template="plotly_white"
    )

    return fig


def create_area_chart(df, x, y, title, x_label=None, y_label=None):
    """Create an interactive area chart."""
    fig = px.area(
        df,
        x=x,
        y=y,
        title=title,
        labels={
            x: x_label or x,
            y: y_label or y
        }
    )

    fig.update_layout(
        template="plotly_white",
        hovermode="x unified"
    )

    return fig
