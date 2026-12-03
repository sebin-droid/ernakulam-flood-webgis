<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" xmlns:ogc="http://www.opengis.net/ogc" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.opengis.net/sld http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>vulnerable_buildings</Name>
    <UserStyle>
      <Title>Vulnerable buildings (risk 4-5)</Title>
      <FeatureTypeStyle>
        <Rule>
          <Title>Building at very high / extreme risk</Title>
          <PolygonSymbolizer>
            <Fill><CssParameter name="fill">#b2182b</CssParameter></Fill>
            <Stroke><CssParameter name="stroke">#67001f</CssParameter><CssParameter name="stroke-width">0.5</CssParameter></Stroke>
          </PolygonSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
