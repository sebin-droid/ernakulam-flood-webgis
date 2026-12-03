<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" xmlns:ogc="http://www.opengis.net/ogc" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.opengis.net/sld http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>flood_risk_raster</Name>
    <UserStyle>
      <Title>Flood risk raster (1-5)</Title>
      <FeatureTypeStyle>
        <Rule>
          <RasterSymbolizer>
            <ColorMap type="values">
              <ColorMapEntry color="#1a9850" quantity="1" label="1 Low"/>
              <ColorMapEntry color="#fee08b" quantity="2" label="2 Moderate"/>
              <ColorMapEntry color="#fc8d59" quantity="3" label="3 High"/>
              <ColorMapEntry color="#d73027" quantity="4" label="4 Very High"/>
              <ColorMapEntry color="#7f0000" quantity="5" label="5 Extreme"/>
            </ColorMap>
          </RasterSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
