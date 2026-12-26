// The ground's colours, shared by the battlefield (view/ground.gdshader) and the campaign map (view/map_terrain.gdshader), so that both show
// the same land (owner note 70). The light and the trees they share are in view/land_look.gd.
uniform vec3 mud_dark : source_color = vec3(0.175, 0.130, 0.085);
uniform vec3 mud_light : source_color = vec3(0.350, 0.270, 0.175);
uniform vec3 grass_dark : source_color = vec3(0.185, 0.205, 0.095);
uniform vec3 grass_light : source_color = vec3(0.300, 0.315, 0.150);
uniform vec3 moss : source_color = vec3(0.200, 0.235, 0.085);
uniform vec3 water_dark : source_color = vec3(0.045, 0.065, 0.055);
