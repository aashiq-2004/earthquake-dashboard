import pandas as pd
import numpy as np
URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_month.csv"

try:
    df = pd.read_csv(URL)
    print("Loaded LIVE data from USGS")
except Exception:
    df = pd.read_csv("all_month.csv")
    print("Loaded LOCAL csv")

cols = ['time', 'latitude', 'longitude', 'depth', 'mag', 'place', 'type', 'net', 'status']
df = df[cols].dropna(subset=['latitude', 'longitude', 'mag'])
df['time'] = pd.to_datetime(df['time'])

def latlon_to_mercator(lat, lon):
    k = 6378137
    x = lon * (k * np.pi / 180.0)
    y = np.log(np.tan((90 + lat) * np.pi / 360.0)) * k
    return x, y
df['x'], df['y'] = latlon_to_mercator(df['latitude'].values, df['longitude'].values)
df['size'] = np.clip(df['mag'] * 3, 3, 30)

print(f"Ready: {len(df)} earthquakes")
print(df[['time', 'place', 'mag', 'type']].head())

from bokeh.plotting import figure, output_file, show
from bokeh.models import ColumnDataSource, HoverTool, LinearColorMapper, ColorBar
from bokeh.transform import transform

# Data source for Bokeh
source = ColumnDataSource(df)

color_mapper = LinearColorMapper(
    palette="Turbo256",
    low=df['mag'].min(),
    high=df['mag'].max()
)

p = figure(
    title="🌍 Global Earthquakes — Last 30 Days (USGS Live Data)",
    x_axis_type="mercator",
    y_axis_type="mercator",
    x_axis_label="Longitude",
    y_axis_label="Latitude",
    width=1100,
    height=650,
    tools="pan,wheel_zoom,box_zoom,reset,save"
)

p.add_tile("CartoDB Positron")

points = p.scatter(
    x='x', y='y',
    size='size',
    source=source,
    fill_color=transform('mag', color_mapper),
    fill_alpha=0.6,
    line_color='black',
    line_width=0.3
)

color_bar = ColorBar(color_mapper=color_mapper, title="Magnitude")
p.add_layout(color_bar, 'right')

hover = HoverTool(tooltips=[
    ("Place", "@place"),
    ("Magnitude", "@mag"),
    ("Depth", "@depth km"),
    ("Type", "@type"),
])
p.add_tools(hover)

from bokeh.plotting import figure, curdoc
from bokeh.models import ColumnDataSource, HoverTool, LinearColorMapper, ColorBar, Slider, Select
from bokeh.transform import transform
from bokeh.layouts import column, row

full_source = ColumnDataSource(df)
source = ColumnDataSource(df)   # this one gets filtered

color_mapper = LinearColorMapper(palette="Turbo256", low=df['mag'].min(), high=df['mag'].max())

p = figure(
    title="🌍 Global Earthquakes — Last 30 Days (USGS Live Data)",
    x_axis_type="mercator", y_axis_type="mercator",
    x_axis_label="Longitude", y_axis_label="Latitude",
    width=1100, height=650,
    tools="pan,wheel_zoom,box_zoom,reset,save"
)
p.add_tile("CartoDB Positron")

points = p.scatter(
    x='x', y='y', size='size', source=source,
    fill_color=transform('mag', color_mapper),
    fill_alpha=0.6, line_color='black', line_width=0.3
)

color_bar = ColorBar(color_mapper=color_mapper, title="Magnitude")
p.add_layout(color_bar, 'right')

p.add_tools(HoverTool(tooltips=[
    ("Place", "@place"), ("Magnitude", "@mag"),
    ("Depth", "@depth km"), ("Type", "@type"),
]))

mag_slider = Slider(
    start=float(df['mag'].min()), end=float(df['mag'].max()),
    value=float(df['mag'].min()), step=0.1, title="Minimum Magnitude"
)

types = ["All"] + sorted(df['type'].dropna().unique().tolist())
type_select = Select(title="Earthquake Type", value="All", options=types)

def update(attr, old, new):
    min_mag = mag_slider.value
    sel_type = type_select.value

    filtered = df[df['mag'] >= min_mag]
    if sel_type != "All":
        filtered = filtered[filtered['type'] == sel_type]

    source.data = ColumnDataSource(filtered).data
    p.title.text = f"🌍 Earthquakes — {len(filtered)} shown (mag ≥ {min_mag}, type: {sel_type})"

mag_slider.on_change('value', update)
type_select.on_change('value', update)

controls = column(mag_slider, type_select, width=300)
layout = row(controls, p)

curdoc().add_root(layout)
curdoc().title = "Earthquake Dashboard"